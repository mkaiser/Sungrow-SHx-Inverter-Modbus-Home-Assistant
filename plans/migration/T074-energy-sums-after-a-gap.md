# T074 - Should the integration repair the Energy dashboard's sums after a long gap itself?

After more than ten days between the YAML package's last statistics and the first start, each lifetime counter's
sum restarts at 0 and the dashboard shows one hugely negative hour
(`.wiki/wiki/sources/gerd-ha-migration-2026-11-21-summary.md`). The migration guide gives the manual repair
(`recorder/adjust_sum_statistics`, `doc/integration_migration.md`); a Repairs issue with a fix could do it in one
click, at the price of writing to the user's statistics. The maintainer's call.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
