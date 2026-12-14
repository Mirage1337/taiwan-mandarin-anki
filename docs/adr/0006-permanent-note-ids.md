# Notes keep our own permanent IDs, not TBCL numbers

Anki matches notes on update by GUID. If a GUID changes, users lose their progress on that note. TBCL's 序號 may be renumbered in a future revision.

So each note gets our own ID when it is first created: `t0001…` for TBCL entries, `s001…` for supplement entries. The GUID is derived from that ID. IDs are never changed or reused, even if an entry is removed. The TBCL number is kept as plain reference data.
