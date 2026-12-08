# Additional CRM journey examples

TC-03 and TC-04 extend the two regression cases with conversion and meeting
workflows. Their wrappers call journey rules in `rules/`; GUIDE-03/04 reuse those
same rules. They have passed the complete eight-file browser scope and remain
outside CI pending an expanded three-run reliability streak. See the single
[execution evidence summary](../EVIDENCE.md).

| Case | Business outcome | Assertions after reopening |
|---|---|---|
| [TC-03](test-cases/TC-03%20lead%20conversion%20preserves%20partner%20and%20contact%20details.yaml) | Convert a lead into a new company prospect/contact | Names, transferred website, contact company, converted lead and Show Partner destination |
| [TC-04](test-cases/TC-04%20lead%20meeting%20preserves%20its%20association%20and%20schedule.yaml) | Create a lead-linked meeting and update its subject | Saved subject, Meeting type, lead association, unchanged start/end values and visibility under the lead |

## Fixture requirements

Use the pinned English 9.1.10 disposable fixture from the [parent README](../README.md).
Run sequentially with enough room on the first result page for the generated
records. The examples select unique visible rows/cards; they do not implement
production-size search or pagination.

TC-03 targets the lead-based CRM process, `crmProcessOnPartner=false`. Do not
change a shared installation's process to make this example run. The wizard
chooses Create new partner and Create new contact. Its unsaved preview is saved
with the conversion warning confirmed, and the optional opportunity is declined.

TC-04 captures Axelor's computed start/end defaults and checks them after two
independent reopenings. It checks schedule persistence, not rescheduling or
timezone conversion. Use no external calendar, guests, reminders or outbound
messaging integration. The generated lead has no email address; invitations and
calendar synchronization are outside this example.

Source definitions: [lead actions](../../../axelor-crm/src/main/resources/views/Lead.xml),
[conversion wizard](../../../axelor-crm/src/main/resources/views/ConvertLeadWizard.xml),
[conversion service](../../../axelor-crm/src/main/java/com/axelor/apps/crm/service/ConvertLeadWizardServiceImpl.java),
[partner view](../../../axelor-crm/src/main/resources/views/Partner.xml),
[event view](../../../axelor-crm/src/main/resources/views/Event.xml) and
[event model](../../../axelor-base/src/main/resources/domains/ICalendarEvent.xml).

## Validate without executing

```bash
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/candidates/test-cases/*.yaml' \
  --rules-path 'tests/E2E/{rules,candidates/rules}/*.txt' --explicit-mutations
```

All 20 rules are needed, including existing navigation dependencies. The option
above belongs to syntax validation and does not synchronize the saved suite.
Authorize a concrete suite/environment and execution scope before a cloud run.

## Fresh views and record ownership

Revisiting an Axelor tab can restore its last form or cached grid. The new lead
navigation helpers explicitly return to the list and use native Refresh before
fresh-state assertions. A previously open grid was observed retaining a deleted
lead while database counts were zero. This handles existing cached-view behavior;
it is not an application cache-invalidation fix. The pinned
[frontend implementation](https://github.com/axelor/axelor-open-platform/blob/v8.2.5/axelor-front/src/views/grid/grid.tsx)
defines the cache and Refresh action.

Generated `leadName` (`TRLEAD...`), `companyName` (`TRCOMP...`) and `eventSubject`
(`TRMEET...` or `TRMEETEDIT...`) identify owned records. Preserve generated values,
record IDs and execution evidence if cleanup stops.

TC-03 first unlinks the contact from its company's Contacts relation and saves
the company, then deletes the lead, contact and company records. It checks that
the contact still exists before its record deletion. Relation-grid Delete removes
an association; record Delete is separate. Do not disable referential integrity.
No address, email or opportunity is intentionally created.

TC-04 deletes the event before its lead, checking All events and the lead's
Events tab. If the subject update is interrupted, use the event's record ID to
recover the same record. Recover only owned data through supported interfaces;
never truncate tables or reset the fixture to hide cleanup failure.

Reconcile browser absence with record identities and fixture counts. These checks
do not claim removal of audit or follower history. Other roles, locales, releases,
calendar delivery and large populated databases need separate coverage.
