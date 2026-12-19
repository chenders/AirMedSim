# Refresh dependency automation and CI runtimes

Replace the stale Actions and Node Docker PRs without resurrecting retired Dockerfiles. Run CI and the demo frontend with Node 22, matching the existing guarded frontend builder's LTS line. Keep Python on 3.12. Update the three proposed Actions to current releases and extend Dependabot to the backend Poetry project and guarded container images. Bound automatic Docker proposals to supported runtime lines; advance those lines as a coordinated change.

Validate workflow and configuration syntax, the changed Docker build, and hosted checks. No live rollout or container restart is included.
