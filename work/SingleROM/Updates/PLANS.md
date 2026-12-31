# PC Builder release updates

An existing portable installation checks the latest public GitHub release on normal startup. One manual kit overlay enables updates on older builds. No publishing during setup. Repository Okxmir/YKW3-PC-Releases stays empty until the owner publishes.

1. Produce a portable ZIP and a signed manifest with independent Launcher, Engine and Tools archives. Keep private signing material outside the release. Reject files outside the distribution allowlist.
2. Check for newer versions before opening the normal WPF window. Keep offline startup bounded. Show progress only after verification. Relaunch the same tool after replacing files under the existing session lock.
3. Validate signatures, payload sizes and hashes, path limits, failed installation recovery and upgrading a running launcher on an isolated copy. Verify unchanged Assets, Runtime and Data files and no additional downloads when current.
4. Deliver the updated kit locally and a manual maintainer workflow. No ROM, generated modules or HD packs in releases. No remote changes to the private desktop edition. No background service.

Assumed stable versions use vMAJOR.MINOR.PATCH. Later changes requiring new artwork or a different generated code format need a separate explicit migration.
