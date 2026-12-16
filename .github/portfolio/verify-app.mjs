// Trusted runner only. Never send App credentials to a configurable host.
import { sign } from 'node:crypto';
import { pathToFileURL } from 'node:url';

const repo = 'PSCHKLLR/PSCHKLLR.github.io';
const slug = 'pschkllr-portfolio-stats';

function check(condition) {
  if (!condition) throw new Error('App verification failed');
}

export async function verifyInstallation(request) {
  const installs = await request('/app/installations?per_page=2');
  check(installs.length === 1);
  const [app] = installs;
  check(app.app_slug === slug && app.repository_selection === 'selected' &&
    app.account.login === 'PSCHKLLR' && app.suspended_at === null &&
    Number.isSafeInteger(app.id) && app.permissions.contents === 'write');
  for (const [name, level] of Object.entries(app.permissions)) {
    check(name === 'contents' || level === 'read');
  }

  // Check the full installation selection using only metadata permission.
  const access = await request(`/app/installations/${app.id}/access_tokens`, 'POST', {
    permissions: { metadata: 'read' },
  });
  check(access.token);
  try {
    check(Object.entries(access.permissions).every(([key, value]) => key === 'metadata' && value === 'read'));
    const list = await request('/installation/repositories?per_page=2', 'GET', null, access.token);
    check(list.total_count === 1 && list.repositories[0].full_name === repo);
  } finally {
    await request('/installation/token', 'DELETE', null, access.token);
  }
}

async function audit() {
  const { CLIENT_ID, PRIVATE_KEY, GITHUB_REPOSITORY, GITHUB_REF } = process.env;
  check(GITHUB_REPOSITORY === repo && GITHUB_REF === 'refs/heads/main' && CLIENT_ID && PRIVATE_KEY);
  const now = Math.floor(Date.now() / 1000);
  const encode = data => Buffer.from(JSON.stringify(data)).toString('base64url');
  const body = encode({ alg: 'RS256', typ: 'JWT' }) + '.' +
    encode({ iat: now - 60, exp: now + 300, iss: CLIENT_ID });
  const key = PRIVATE_KEY.replaceAll('\\n', '\n');
  const jwt = body + '.' + sign('RSA-SHA256', Buffer.from(body), key).toString('base64url');
  await verifyInstallation(async (path, method = 'GET', data, token = jwt) => {
    const response = await fetch('https://api.github.com' + path, {
      method,
      headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
      redirect: 'error',
      signal: AbortSignal.timeout(15_000),
      body: data ? JSON.stringify(data) : undefined,
    });
    check(response.ok);
    return response.status === 204 ? null : response.json();
  });
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    await audit();
    console.log('Verified the portfolio-only installation and Contents as its only write permission.');
  } catch {
    console.error('App audit failed. Check configuration, installation selection, permissions and API availability.');
    process.exitCode = 1;
  }
}
