# Release train

Every night the train builds each flavor on each active branch.

- Active branches: `main`, `release-4.2`, `hotfix`
- Flavors: `opt`, `asan`, `tsan`, `arm64`

A candidate id is `<branch>/<flavor>`, for example `main/asan`. Every combination is built
every night, and all of them are candidates.
