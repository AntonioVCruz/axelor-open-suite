# Additional CRM journey candidates

The complete set passed an authoritative root-baseline run on 2026-12-08: [eight cases, zero failures](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/j87oyHoELoznZyg75). Independent read-back confirmed all eight saved case bodies and 20 rules, with no extra or missing objects. This is four distinct TCs and four overlapping guides. Browser cleanup restored the empty business fixture. The expanded three-run reliability streak and hosted CI remain unestablished; existing CI file selection is unchanged.

Two additional testRigor cases extend the two verified cases in `../test-cases`.
These files have passed browser verification and remain candidates pending an expanded reliability streak.
They are outside the existing CI glob and do not carry `axelor-crm-regression`.
The existing two-case run evidence does not apply to these cases or their rules.

| Case | Business outcome | Assertions after reopening |
|---|---|---|
| [TC-03](test-cases/TC-03%20lead%20conversion%20preserves%20partner%20and%20contact%20details.yaml) | Convert a lead into a new company prospect and a new contact | Prospect name and transferred website; contact first/last names and main company; converted lead and its Show Partner destination |
| [TC-04](test-cases/TC-04%20lead%20meeting%20preserves%20its%20association%20and%20schedule.yaml) | Schedule a meeting from a lead, then update its subject | Subject, meeting type, lead association and unchanged start/end values; visibility from the lead's Events tab |

The case wrappers call complete journey rules under `rules/`. The article guides
reuse these same rules so fixes do not need to be applied to two copies.

## Current verification

TC-03, TC-04 and all four guide files passed together in cloud run [Xw6BesTxBpD2FB92q](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/Xw6BesTxBpD2FB92q)
on 2026-12-08. CLI exit was 0; JUnit reported 6 tests and no failures, errors or
skips. Six exact remote case/flow outcomes matched the report, with no step
warnings or active errors. Browser cleanup left zero leads, loss reasons,
partners, events and opportunities. The original two cases and ten rules retain
their verified hashes and remain the existing CI selection.

Strict syntax validation supplied all 20 local rules. The initial failures
were retained, including the first standalone runs `fveawhnEFABbZS79u` and
`DFdB5D3dCRMsJkp7b` and guide batch `sxAEvT6wSgwLp5e3m`. Those failures drove the
form-load wait, explicit input captures, form-targeted mouse scrolling, corrected
popup confirmation, saved grid Type check and company/contact unlink sequence.
Native API recovery in failed attempts is separate from the final browser cleanup.

This is one clean combined verification of the corrected scope. It does not
establish three consecutive clean runs or hosted CI compatibility.

## Revisited views and fresh data

Axelor can restore the last record form when a menu action revisits an open tab.
The candidate helpers explicitly return to the list. They also use its native
Refresh action before fresh-state assertions: in run `Cwffb8kKHwEgTB5v7`, Opened
leads still displayed a deleted lead from its cached data while backend counts
were zero. The corrected tests refresh and then verify absence. The application
cache behavior itself was not changed; the observation is an issue candidate,
not evidence of a failed backend deletion. See the pinned
[grid cache and Refresh implementation](https://github.com/axelor/axelor-open-platform/blob/v8.2.5/axelor-front/src/views/grid/grid.tsx).

## Fixture and source basis

Use the pinned English 9.1.10 fixture documented in the [parent README](../README.md).
Both cases generate their own lead. TC-03 also generates a company/contact;
TC-04 generates a meeting. Run sequentially in a disposable fixture with enough
room in the first result page for the generated records. These examples select
unique visible rows, not a search/pagination implementation for a populated CRM.

TC-03 specifically targets `crmProcessOnPartner=false`, the local fixture's mode
observed read-only on 2026-12-08. Do not switch a shared instance's CRM process to
make it run. The wizard explicitly selects **Create new partner** and **Create
new contact**. In this mode, Validate opens an unsaved partner form; saving it
must confirm the conversion warning. The case declines the optional opportunity.
CRM's alternative prospect-status process is outside this case.

TC-04 uses Axelor's computed start/end defaults and verifies those same values
after two independent list reopenings. It does not claim date validation,
rescheduling, timezone conversion, calendar synchronization or invitation delivery.
The disposable fixture must have no external calendar, guests or reminders and
no outbound messaging integration. The lead has no email address. Inspect
calendar/organizer defaults before the first execution; do not send invitations.

Source inspected for the candidates:

- [Lead actions and meeting context](../../../axelor-crm/src/main/resources/views/Lead.xml)
  expose Convert, Show Partner and Create a meeting with `_eventLead`.
- [Conversion wizard](../../../axelor-crm/src/main/resources/views/ConvertLeadWizard.xml),
  [controller](../../../axelor-crm/src/main/java/com/axelor/apps/crm/web/ConvertLeadWizardController.java)
  and [service](../../../axelor-crm/src/main/java/com/axelor/apps/crm/service/ConvertLeadWizardServiceImpl.java)
  define the partner/contact mapping and converted lead state.
- [CRM partner view](../../../axelor-crm/src/main/resources/views/Partner.xml)
  defines the save warning and optional opportunity popup.
- [Event view](../../../axelor-crm/src/main/resources/views/Event.xml) and
  [calendar-event model](../../../axelor-base/src/main/resources/domains/ICalendarEvent.xml)
  define the subject, lead, required schedule and event type.
- [CRM menus](../../../axelor-crm/src/main/resources/views/Menu.xml) define
  All prospects, Contacts, Closed leads and All events.

## Validate without executing

From the repository root, with CLI 3.0.0 and the designated suite credentials
supplied through `TESTRIGOR_API_KEY`:

```bash
: "${TESTRIGOR_SUITE_ID:?Set the designated suite ID}"
: "${TESTRIGOR_API_KEY:?Set the token in the environment}"
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/candidates/test-cases/*.yaml' \
  --rules-path 'tests/E2E/{rules,candidates/rules}/*.txt' \
  --explicit-mutations
```

Here `--explicit-mutations` belongs to syntax validation: it resolves only the
supplied rule definitions. This is not an execution or suite-replacement command.
Supply both rule directories, including nested dependencies.

For another environment or changed inputs, agree the suite, scope and run budget. Start with
each candidate alone, inspect screenshots/field targets and recover any residue
before another write run. Then establish three consecutive clean runs at fixed
inputs for whichever expanded scope is to be called reliable. No candidate is
included in CI until browser behavior and cleanup have been verified.

## Ownership and recovery

The generated values `leadName` (`TRLEAD...`), `companyName` (`TRCOMP...`) and
`eventSubject` (`TRMEET...` / `TRMEETEDIT...`) identify the owned records. The
meeting's subject changes but its record remains the same. Preserve the generated
values, record IDs and run evidence if execution stops before cleanup.

TC-03 first removes the owned contact from its company's Contacts relation.
The relation-grid Delete action filters that association from the form value;
the test saves the company, then removes the converted lead, contact and company
records. It verifies that the contact still exists before its record deletion.
The exact plural relation confirmation distinguishes unlinking from normal
record deletion. Each deletion is followed by a list check, with explicit Refresh
on the lead grids. Do not remove a pre-existing partner/contact or disable
integrity checks. No address, email or opportunity is intentionally created.

TC-04 removes the event before the lead and checks both All events and the lead's
Events tab before deleting the lead. Inspect the event's identifier if the
subject update is interrupted. Plain unsynchronized events use the native
repository's removal path; synchronized calendar deletion is outside this scope.

UI absence checks must be reconciled with the exact created record IDs and
fixture counts during execution review. They do not establish table-wide cleanup
or removal of audit/follower history. Never truncate tables or reset the fixture
to hide a failed cleanup.

Remaining work includes an expanded three-run reliability streak, hosted CI,
other application revisions and independent contribution review. The tested
fixtures have no external calendar or mail account. Calendar synchronization,
invitations, role permissions and production-size pagination remain outside scope.
