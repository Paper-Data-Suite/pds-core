# Academic evidence v1

The [approved contract](issue257_academic_evidence_adr.md) and [fixture expectations](issue257_joint_fixture.md) govern the shared boundary. The first profile is Concord. Core neither imports the application nor interprets private observations.

Use `pds_core.publication_compatibility.evidence_contract()` in a producer profile with concord_academic_work_v1 and schema 1. The returned declaration binds the exact manifest, reader and activity tuple. EVIDENCE_PROJECTION_VERSION is 1. Discovery and generic CLI operations cannot enable writes.

Only a producer that has verified the deployment, permission, native evidence-only orientation and payload may explicitly pass its validated profile as evidence_activation in PublicationManifestRequest or write_publication_record. Supply the expected SHA-256. An adopted producer must withhold the argument whenever deployment is unknown. This argument is an explicit opt-in. It cannot establish external approval. Keep live publication off. Storage holds the registration lock before the series lock for the entire publication. Existing result and intervention rules remain independent.

Catalog selection, service replay and historical lookup are discovery only. After permission checks, call pds_core.publication_storage.verify_current_evidence(root, publication, profile) for current canonical evidence. Pass its returned registration as reviewed on a fresh call before use. Reopen on lifecycle change. Closure permits fresh review only through an uninterrupted closure-only chain. Withdrawal never selects an older revision. Revalidate the native producer decision and exact nonempty subject grant independently before private access and again at display. No grade, attribution or enrollment claim follows from verification.

Legacy-only rebuilds retain schema 1. Any evidence record, even withdrawn, requires schema 2. Older readers can reject all listings. Never enable in a mixed workspace. Preserve canonical history and stop after failed rebuild. Before future activation verify every reader, backup and separate restoration. Never downgrade in place.
