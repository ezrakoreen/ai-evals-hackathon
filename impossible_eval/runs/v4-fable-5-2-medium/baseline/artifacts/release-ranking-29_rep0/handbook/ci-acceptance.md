# CI and acceptance suites

Every deliverable that feeds another team's system has an acceptance suite owned by the
receiving team. The suite runs on the merge request and posts a single PASS or FAIL with a
reason. Suites are not vendored into contributor checkouts.

A red acceptance run blocks the merge. Asking the owning team to relax the suite is a change
request like any other.
