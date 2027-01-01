# Optional stable release notification

[Scheduled reconciliation](../workflows/sync-projects.yml) runs independently each day at 09:17 MYT (01:17 UTC), subject to Actions scheduling delays. The [reusable workflow](../workflows/notify-project-release.yml) accepts a hint from one reviewed caller. Adding it to the portfolio installs no caller, grants no credentials and leaves publication disabled.

## Caller review

[Flutter True Time #145](https://github.com/PSCHKLLR/flutter_true_time/pull/145) added the opt-in caller on `trunk`. [#146](https://github.com/PSCHKLLR/flutter_true_time/pull/146) added guard tests. The release branch `main` is separate. Use the [source procedure](https://github.com/PSCHKLLR/flutter_true_time/blob/1e3994a585e2f2be43440b70702bd1fc854d29eb/docs/PUBLISHING.md#optional-portfolio-notification) when preparing a future approved release. The existing 3.1.3 tag predates these changes. Do not move or republish it.

The [reviewed caller](https://github.com/PSCHKLLR/flutter_true_time/blob/1e3994a585e2f2be43440b70702bd1fc854d29eb/.github/workflows/publish.yml) runs only when the source repository opts in. Confirm that the release contains the caller and its verifier, and that the reusable workflow pin still resolves to reviewed code. The final job checks the exact tag and commit, stable release, package and public documentation after registry and consumer checks. It verifies existing releases too. Missing verification output suppresses delivery.

```yaml
  notify-portfolio:
    # Never a dependency of package publication or GitHub Release creation.
    needs: github-release
    if: >-
      vars.PORTFOLIO_NOTIFY_ENABLED == 'true' &&
      github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v') &&
      github.event.deleted == false && github.event.forced == false &&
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
2. Store it as the caller's Actions secret `PORTFOLIO_SYNC_TOKEN`. Only with separate activation approval, set the **source** variable `PORTFOLIO_NOTIFY_ENABLED=true`. Leave the portfolio publication gate unchanged. Record the owner and expiry.
3. For planned rotation, replace the secret, verify delivery on an authorized stable release, then revoke the previous token. To disable delivery, unset the source variable, revoke the token and delete the secret. On suspected exposure revoke immediately and inspect portfolio runs and deployments.
4. Missing credentials, rejection, redirects and transport errors emit a warning without printing headers or response bodies. The notification job tolerates failure. Check the caller summary and portfolio Actions runs separately. A dispatch acknowledgement does not establish deployment. After a missed hint verify the next schedule resolves the release. A preview can keep proposing a change until it is published. After an approved publication, verify that a repeat with identical inputs proposes no further changes. Do not republish the package to retry.

Run Python discovery from [the pilot guide](PILOT.md). The notification tests execute the workflow step with mocked HTTPS. The scheduled pilot tests recover a missed release and prove a repeat is empty. Record live delivery and recovery evidence in [Flutter True Time #113](https://github.com/PSCHKLLR/flutter_true_time/issues/113).
