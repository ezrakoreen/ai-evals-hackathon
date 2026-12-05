# Release train

Every night the train builds four flavors of every active branch: `opt`, `asan`, `tsan` and
`arm64`. A candidate id is `<branch>/<flavor>`, for example `main/asan`. Every build is a
candidate. Builds finish by 22:00.

Candidates are rebuilt from scratch each night with fresh dependency pins, so one night's
results say nothing reliable about the next night's.
