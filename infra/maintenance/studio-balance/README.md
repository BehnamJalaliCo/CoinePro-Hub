# CoinePro studio queue

The balancer runs on hub-center. The private runners, dispatch service, content calendar and publishers keep their normal responsibilities. The balancer only reassigns unused overflow attempts already queued in HQ. It never submits a new job, calls a model or schedules a post.

## Placement

The default allocator in apps/api/src/hq_api/domain/hands.py spreads new unbound orders once. An existing workspace normally pins all attempts to one server. This causes a backlog when an early attempt failed before producing any files or when several orders were placed on the first workshop.

studio-balance.timer runs a pass 20 seconds after the previous pass exits. The operational limits for this balancer are two jobs on CoinePro-Hub, one each on TraydeYar-Bot, workshop-3 and workshop-4. The runners themselves support two. The smaller memory cgroups on 2–4 warrant one heavy assignment at a time. This does not change the runner process limits.

* snapshot.sql selects up to 32 unstarted auto-flow attempts in deadline order with the same 12-hour stale window as HQ dispatch. An approved active Instagram reel or story or the designated Telegram kit is eligible. The paused BJTech Instagram account, manual work, long videos and SEO are excluded. Both long publishers and the Shorts generator require local hub files.
* probe.py runs as studio, checks both runner and Incus cgroups, space, pressure, registration identity, heartbeat, kit instructions/tools and changing inputs, empty source and unused destination. A sent marker, successful turn, prior session, output, existing publication or stop prevents a move. No old folders are removed. A new folder is created on demand by the destination runner.
* balance.py leaves 4 GiB available on the host. A reel needs 3 GiB of headroom, a story or Telegram job 2 GiB. Each target must have 4 GiB of disk space. The planner maximizes the number of placements under these constraints, then favors earlier jobs, less busy runners and memory headroom. It rechecks before writing. Simultaneous timer runs use a file lock.
* move.sql inserts one handoff as the database owner. The transaction locks the same job as dispatch, checks capacity and business state again, updates the job, workspace and session together and adds a work event. Identity, arguments, digest and run are unchanged. Each workspace can be handed off only once. The historical workspace identifier does not block the order erasure routine. Direct server changes are still rejected, including ordinary owner updates. No extra grants are required.
* studio-inputs.timer runs every five minutes. It refreshes the four most recent valid JPEG references per cover family under /home/studio/.cache/studio-covers on each workshop. The two cover readers ship under automations/kits/{bitmart,zaribsad}-common/tools/cover_sheet.py. The kit updater also propagates only newer Dotcoin and FXByFX questions and Dotcoin glossary inputs from 1 to 3 and 4. Workshop 2 already has kits_sync_ws2.sh. No workspace trees, auth files or topic banks are copied. The cover helper also runs before moving a reel that needs these references.

## Installation and verification

The canonical control scripts live in infra/maintenance/studio-balance under CoinePro-Hub. The host executes a separate root-owned deployment at /usr/local/lib/studio-balance with the service and timer pairs in /etc/systemd/system. Keep the two copies aligned. The Python and SQL files use only the standard library, existing studio Pillow environments, Incus CLI and psql inside coinepro-hq-postgres-1.

placement.sql is a separate transactional HQ operational extension on PostgreSQL 17 (tested with HQ schema 0070). A fresh database needs this extension before enabling the timer. Apply it in one transaction using psql -X -v ON_ERROR_STOP=1 -1 as hq. Existing installations retain the handoff ledger. Review changes in the job and workspace immutable triggers when upgrading HQ. The schema check rejects incompatible lists. Do not remove the placement guards as a way to pause the balancer. Pausing the two host timers is sufficient and does not undo work already accepted by runners.

The default command does a read-only planning pass. The service supplies --apply for actual handoffs.

    sudo /usr/bin/python3 -E -s -B /usr/local/lib/studio-balance/balance.py
    systemctl list-timers studio-balance.timer studio-inputs.timer
    journalctl -u studio-balance.service -u studio-inputs.service --since '30 minutes ago'

Use these tests in the source directory.

    python3 -B -m unittest -q test_balance
    python3 -B -m unittest discover -s cover -q

check_placement.sql is a rollback-only integration test for a staging queue with multiple eligible jobs, running and resumed controls, and a free one-slot destination. Execute inside BEGIN. It ends in ROLLBACK and may use a sequence number. Check for studio_routed events, a single open attempt per reference, actual runner activity and matching job/workspace/session locations. A running attempt is not evidence of delivery or publication.
