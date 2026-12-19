# Local UAT checklist — not completed by the build environment

Use fictional data, separate browser profiles or sequential sign-ins for different roles. Do not use real money or citizen data.

- [ ] Run dependency checks, DB preflight, migration dry-run and actual migration on a fresh local database.
- [ ] Seed catalog (195 entries), starter roles and fictional fees; create Super Admin and optional test users.
- [ ] Confirm both logins render on desktop and mobile. Verify citizen pages not shown before login; attempt cross-portal login and direct URLs.
- [ ] Upload a valid DSCC logo (or fictional placeholder image), check both portal headers; try invalid file and oversized file; test all themes.
- [ ] Review Menu 16.8: original names, reserved rows, active flags. Revoke an action/menu grant, confirm server rejects direct requests. Attempt access to another citizen/factory's records.
- [ ] Public manufacturer application; save confidential tracking reference; Corporation verifies, technical reviewer reviews, committee recommends, government approves, Corporation issues. Confirm rejected application cannot issue. Create factory user in approved organization.
- [ ] Factory requests two chassis; check no invoice before approval and no chassis before UAT payment. Return/correct a quantity, approve, simulate payment; ensure duplicates rejected. Produce, pass QC, sell to existing citizen username. Test defective and rework paths.
- [ ] Citizen registers sold chassis; attempt duplicate registration and other citizen's chassis. General fee payment → fitness application → fitness fee payment → scheduled inspection. Try early inspection, fail/reinspection, DMP return and countersign. Confirm only after countersign can formal license application be submitted. Corporation approval → license fee → simulated payment → temporary reference. Verify unpaid actions are denied.
- [ ] Print authorization, record production, QC reject/reprint, all 3 QC checks, dispatch, failed delivery retry, delivery. Confirm verification before delivery fails and delivered UAT verification discloses no owner data. Print / Save PDF only for non-official samples.
- [ ] Test UAT receipt and Excel export, scoped dashboard numbers; fee updates must not change historical invoice values.
- [ ] Accounts Preparer creates matching and mismatching records; Accounts Approver approves only a match. Same person cannot approve their own record. Duplicate reference denied.
- [ ] Review audit records and error handling; check CSRF, file access, direct URL permission restrictions, concurrent submissions and financial posting uniqueness.
- [ ] Check all mapped source menus in relevant roles. Reserved entries are documented and not functional pages; do not mark complete.
- [ ] Review deployment blockers and complete remaining modules before any production planning.
