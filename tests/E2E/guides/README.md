# Axelor testRigor guide flows

The complete set passed an authoritative root-baseline run on 2026-12-08: [eight cases, zero failures](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/j87oyHoELoznZyg75). Independent read-back confirmed all eight saved case bodies and 20 rules, with no extra or missing objects. This is four distinct TCs and four overlapping guides. Browser cleanup restored the empty business fixture. The expanded three-run reliability streak and hosted CI remain unestablished; existing CI file selection is unchanged.

Four executable examples show how testRigor can exercise everyday CRM work in
Axelor: maintaining a lead, closing/reopening it, converting it to a prospect and
contact, and scheduling a follow-up. They intentionally overlap the regression
cases. They are educational examples, not four additional distinct journeys.

Priority is based on business impact and the central place of these tasks in
Axelor's CRM interface. No production traffic analytics were available, so this
is not a measured ranking of Axelor's most-used features. Sales, purchasing,
invoicing and role permissions would require separate fixture and scope work.

The organization follows the supplied [OFBiz guide reference](https://github.com/AntonioVCruz/ofbiz-framework/blob/0131e1ab510f24944783a604b6515dc121c5c679/tests/E2E/guides/README.md).
Axelor's examples use its own actions, fields, relationships and cleanup paths.

| Guide | User journey and why it matters | testRigor technique | Coverage overlap |
|---|---|---|---|
| [GUIDE-01](test-cases/GUIDE-01%20maintain%20lead%20details.yaml) | Maintain lead details; sales staff need saved changes to survive reopening | Generated data, reusable navigation, saved-input assertions, update and deletion | TC-01 |
| [GUIDE-02](test-cases/GUIDE-02%20close%20and%20reopen%20a%20lead.yaml) | Close an unsuccessful lead with a reason and reopen it for follow-up | Negative validation, generated related data, state-specific lists, dependency cleanup | TC-02 |
| [GUIDE-03](test-cases/GUIDE-03%20convert%20a%20lead%20into%20a%20prospect%20and%20contact.yaml) | Convert a qualified lead; losing identity or company links disrupts the handoff | Nested rules, wizard selections, cross-record assertions, ordered cleanup | TC-03 candidate |
| [GUIDE-04](test-cases/GUIDE-04%20schedule%20and%20update%20a%20lead%20meeting.yaml) | Schedule and update a lead follow-up; its association and schedule must persist | Parent-to-popup context, captured computed values, repeated reopening, child-first cleanup | TC-04 candidate |

## Evidence status

All four guides passed with TC-03/04 in cloud run [Xw6BesTxBpD2FB92q](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/Xw6BesTxBpD2FB92q) on
2026-12-08. CLI exit was 0; JUnit reported 6 tests and no failures/errors/skips;
all six exact remote flows passed without step warnings or active errors.
Browser cleanup restored zero leads, reasons, partners, events and opportunities.

The first guide batch `sxAEvT6wSgwLp5e3m` had two passes and two failures; failed
attempts were preserved rather than relabelled. Corrections cover stale-form and
label captures, nested scrolling, list/form state, the meeting popup's OK button,
saved Type verification and unlinking the contact before deletion. See the
[candidate findings and cached-tab observation](../candidates/README.md).

GUIDE-01/02 adapt TC-01/02 with separate generated prefixes and guide labels.
GUIDE-03/04 reuse the candidate rules. Native recovery from earlier failed
attempts is separate from this successful browser cleanup. One clean combined
verification is not a three-run reliability streak for this expanded scope.

At the pinned source, `axelor-crm` has no native Java test sources. These examples
exercise generated forms, action bindings and persistence together; they do not
replace native service tests or establish a confirmed application defect.

## GUIDE-01: maintain lead details

Create a lead with a generated name and an initial enterprise value. Save it,
return to Opened leads, select its unique row, and read the saved input. Update
the enterprise, reopen again and check the new value before deleting the lead.

The important demonstration is checking the reopened record, not just a toast:

```text
crm-reopen-test-lead
grab value from "Enterprise name" and save it as "reopenedEnterprise"
check that stored value "reopenedEnterprise" itself contains "E2E updated enterprise"
```

The guide owns only its `TRGUIDELEAD...` lead. The underlying form and grid
actions are in [Lead.xml](../../../axelor-crm/src/main/resources/views/Lead.xml).

## GUIDE-02: close and reopen a lead

Create a unique loss reason and lead. Open Lose and submit without a reason;
assert **A lost reason must be selected**. Select the owned reason, confirm,
reopen the exact lead from Closed leads, reset it, and reopen it from Opened
leads. Delete the lead, then its reason.

```text
click "Confirm lost reason"
check that page contains "A lost reason must be selected"
check that button "Confirm lost reason" is enabled
enter stored value "lossReason" into "Lost reason"
click stored value "lossReason"
```

This illustrates a rejected action followed by the valid action. It checks
loss/reset behavior and identity after reopening; it does not read the persisted
loss-reason field or prove that reset clears that field. Its owned values use
`TRGUIDELEAD...` and `TRGUIDEREASON...`. The loss wizard and reset action are in
[Lead.xml](../../../axelor-crm/src/main/resources/views/Lead.xml).

## GUIDE-03: convert a qualified lead

The complete implementation is
[crm-lead-conversion-journey](../candidates/rules/crm-lead-conversion-journey.txt).
Create a unique lead/company name and website. Convert using Create new partner
and Create new contact, finish saving the preview and decline the optional
opportunity. Reopen the prospect, contact and converted lead through separate
lists. Check names, the transferred website, the contact's main company and
the lead's Show Partner destination. Unlink the contact from the company's
Contacts relation, then remove the three owned records.

```text
grab value from input "Main company" and save it as "savedMainCompany"
check that stored value "savedMainCompany" itself contains stored value from "companyName"
```

This goes beyond testing that the wizard opened: the resulting records must
exist and retain the right relationships. It targets the standard lead-based
CRM process only. See the [candidate prerequisites and recovery notes](../candidates/README.md).

## GUIDE-04: schedule a lead follow-up

The complete implementation is
[crm-lead-meeting-journey](../candidates/rules/crm-lead-meeting-journey.txt).
Create a unique lead and use its Create a meeting action. Capture the computed
start/end values and save the meeting. Reopen from All events, check the exact
subject, lead and schedule, update the subject, and reopen again. Also check
visibility from the lead. Delete the event before the lead.

```text
grab value from input "Start date" and save it as "reopenedStart"
check that stored value "reopenedStart" itself is equal to stored value "eventStart"
```

Capturing a computed default avoids hard-coded calendar dates. This demonstrates
schedule persistence, not rescheduling or calendar delivery. There are no test
guests, invitations or reminders. See the [candidate fixture limits](../candidates/README.md).

## Validate and select the guides

Use the isolated English fixture and CLI 3.0.0 described in the
[E2E README](../README.md). Credentials and the target URL belong in runtime
configuration, not these examples. Start at the suite's configured application
URL; `login` uses its protected app authentication.

From the repository root, syntax validation for all four guide files is:

```bash
: "${TESTRIGOR_SUITE_ID:?Set the designated suite ID}"
: "${TESTRIGOR_API_KEY:?Set the token in the environment}"
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/guides/test-cases/*.yaml' \
  --rules-path 'tests/E2E/{rules,candidates/rules}/*.txt' \
  --explicit-mutations
```

Both rule directories are required: new journeys call existing navigation and
record rules. The wrappers have `axelor-crm-guide` and per-guide labels; they
are outside the existing CI selection. Validation's `--explicit-mutations`
does not replace the saved suite. A run is a separate approved cloud operation
and may persist supplied inputs. Use a dedicated suite and an explicitly
selected guide scope; do not add guide files to a regression run by accident.

Run sequentially and inspect the exact created record IDs. If cleanup stops,
retain generated values, IDs and run artifacts, recover only the owned records
through supported interfaces, and verify the baseline before another write run.
Use the same empty/small disposable fixture assumed by the examples; the list
selection rules do not paginate a populated production database.

For GUIDE-03 unlink the company/contact relation, save, then delete lead,
contact and prospect. For GUIDE-04 delete meeting,
then lead. Reconcile UI absence with owned IDs and fixture counts; do not claim
that audit/follower records are removed. See the candidate recovery notes for
the remaining rendered assumptions and external-calendar restrictions.

Require three consecutive clean runs of the exact selected scope at fixed
inputs before claiming reliability. Keep guide results separate when executed
separately; neither the old two-case evidence nor a syntax pass proves these
four guides work together.

Validation on 2026-12-08: all six files passed strict syntax validation with
all 20 local rules and then passed browser execution together. Local YAML,
Markdown links and CLI file selection were checked. Hosted CI and a three-run
reliability streak for the expanded scope remain separate pending work.
