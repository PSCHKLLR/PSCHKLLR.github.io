# Optional stable release notification

[Scheduled reconciliation](../workflows/sync-projects.yml) runs independently. The [reusable workflow](../workflows/notify-project-release.yml) accepts a hint from one reviewed caller. Adding it to the portfolio installs no caller, grants no credentials and leaves publication disabled.

## Caller review

For [Flutter True Time #113](https://github.com/PSCHKLLR/flutter_true_time/issues/113), obtain separate source-owner approval. Verify the public repository ID, name, workflow path and package mapping at adoption. Pin the reviewed workflow commit below only after merge. If merging rewrites history, verify the workflow bytes and use the reachable full merge SHA instead.

The source workflow must expose a `verified_stable` output from its final job. Set it to the string `true` only after publish, registry checks, consumer tests and GitHub release verification succeed. Check the exact tag and commit, stable package version and public documentation. Inspect existing releases too. A successful job alone can include a prerelease or an existing release. The following job belongs in the source repository's `.github/workflows/publish.yml` after those checks exist.

```yaml
  notify-portfolio:
    needs: github-release
    if: >-
      github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v') &&
      needs.github-release.result == 'success' &&
      needs.github-release.outputs.verified_stable == 'true'
    permissions: {}
    uses: PSCHKLLR/PSCHKLLR.github.io/.github/workflows/notify-project-release.yml@ffd7a9cbfea1cd9bb8902948e1d7fe459124729e
    with:
      project: flutter_true_time
      ref: ${{ github.ref }}
    secrets:
      PORTFOLIO_SYNC_TOKEN: ${{ secrets.PORTFOLIO_SYNC_TOKEN }}
```

The called job checks the caller repository name and numeric ID, workflow path, push event, tag format, deletion flag, slug and optional matching ref. It checks out no code. A stable-looking tag is only a hint. Old and duplicate calls can request another reconciliation but cannot choose a revision or URL. The only request targets `sync-projects.yml` on portfolio `main` with the registered slug and `publish: true`. The receiver resolves current public inputs again for all enabled projects. With `PORTFOLIO_SYNC_APPROVED` unset it runs a read-only preview. Enabling that variable also enables scheduled writes and requires separate approval.

## Credential decision and recovery

GitHub's [fine-grained permissions table](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens#repository-permissions-for-actions) lists **Actions write** for [workflow dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event). A token with that permission can also dispatch other eligible workflows and manage runs in the selected repository. The fixed endpoint limits this job only. Anyone controlling a caller with access to its secret could use the token directly. Review source maintainers, tag protections, workflow edits and every dispatchable portfolio workflow before granting access. If that scope is unacceptable, keep schedules only.

1. After owner approval, create a separate short-lived fine-grained token for each caller. Select only the portfolio repository and grant Actions write with GitHub's mandatory metadata access. Keep Contents write, the publishing App key, inherited secrets and alternative dispatch transports out of the caller.
2. Store it as the caller's Actions secret `PORTFOLIO_SYNC_TOKEN`. Record the owner and expiry. Rotate by replacing the secret, verifying delivery on an authorized stable release, then revoking the previous token. Revoke immediately on suspected exposure or removal, delete the secret, and inspect portfolio runs and deployments.
3. Missing credentials, rejection, redirects and transport errors emit a warning without printing headers or response bodies. The notification job tolerates failure. Check the caller summary and portfolio Actions runs separately. A dispatch acknowledgement does not establish deployment. After a missed hint verify the next schedule resolves the release and that a repeat proposes no further changes. Do not republish the package to retry.

Run Python discovery from [the pilot guide](PILOT.md). The notification tests execute the workflow step with mocked HTTPS. The scheduled pilot tests recover a missed release and prove a repeat is empty. Live caller evidence belongs to #113.
