# Axelor CRM guide flows

Four executable examples demonstrate maintaining a lead, closing/reopening it,
converting it into a company/contact and scheduling a follow-up. They overlap the
four TCs and do not represent four additional distinct journeys. Their priority
comes from CRM business impact; no production traffic ranking is claimed.

The organization follows the supplied [OFBiz guide reference](https://github.com/AntonioVCruz/ofbiz-framework/blob/0131e1ab510f24944783a604b6515dc121c5c679/tests/E2E/guides/README.md).
Axelor's actions, assertions and recovery paths are specific to this fixture.
See [execution evidence](../EVIDENCE.md) for the complete eight-file pass and the
separate two-case hosted scope. An expanded reliability streak remains pending.

| Guide | User journey | testRigor demonstration | Overlap |
|---|---|---|---|
| [GUIDE-01](test-cases/GUIDE-01%20maintain%20lead%20details.yaml) | Maintain lead details | Generated data, independent reopening, saved-input assertions and update | TC-01 |
| [GUIDE-02](test-cases/GUIDE-02%20close%20and%20reopen%20a%20lead.yaml) | Close and reopen a lead | Missing-reason validation, valid transition and dependency cleanup | TC-02 |
| [GUIDE-03](test-cases/GUIDE-03%20convert%20a%20lead%20into%20a%20prospect%20and%20contact.yaml) | Convert a qualified lead | Wizard selections, cross-record relationships and ordered cleanup | TC-03 |
| [GUIDE-04](test-cases/GUIDE-04%20schedule%20and%20update%20a%20lead%20meeting.yaml) | Schedule a follow-up | Popup context, captured defaults and repeated reopening | TC-04 |

GUIDE-01/02 adapt the regression cases with guide-specific generated prefixes and
labels. GUIDE-03/04 call the shared additional-journey rules.

## Maintain and reopen a lead

GUIDE-01 creates a lead, checks its saved enterprise after reopening, changes the
enterprise and reopens it again before deleting it. The assertion reads the
saved field rather than relying on a success notification:

```text
crm-reopen-test-lead
grab value from "Enterprise name" and save it as "reopenedEnterprise"
check that stored value "reopenedEnterprise" itself contains "E2E updated enterprise"
```

GUIDE-02 submits Lose without a reason, checks the validation, then selects its
owned reason. It reopens the lead in Closed leads, resets it and reopens it in
Opened leads. It deletes the lead before its reason. This verifies validation
and state transitions, not the saved reason field or whether reset clears it.

## Convert a lead and check its relationships

[crm-lead-conversion-journey](../candidates/rules/crm-lead-conversion-journey.txt)
creates the lead/company identity and website, completes conversion and declines
the optional opportunity. It independently reopens the prospect, contact and
converted lead, checks the transferred fields and uses Show Partner.

```text
grab value from input "Main company" and save it as "savedMainCompany"
check that stored value "savedMainCompany" itself contains stored value from "companyName"
```

Cleanup unlinks the company's contact relation, saves, then deletes lead,
contact and company. See the [process prerequisites and recovery notes](../candidates/README.md).

## Schedule and update a meeting

[crm-lead-meeting-journey](../candidates/rules/crm-lead-meeting-journey.txt)
uses the lead's Create a meeting action, captures computed start/end values and
saves with OK. It reopens the event from All events, checks the lead, subject,
Meeting type and schedule, changes the subject and reopens again. It also checks
visibility from the owning lead, then deletes the event before the lead.

```text
grab value from input "Start date" and save it as "reopenedStart"
check that stored value "reopenedStart" itself is equal to stored value "eventStart"
```

This checks schedule persistence with no fixed calendar date. Invitations,
reminders, guests and calendar synchronization are outside the fixture.

## Validate and select the guides

Use CLI 3.0.0 and the isolated English fixture from the [parent README](../README.md).
The suite supplies protected application authentication; the configured run URL
opens automatically. All 20 rules are required for validation:

```bash
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/guides/test-cases/*.yaml' \
  --rules-path 'tests/E2E/{rules,candidates/rules}/*.txt' --explicit-mutations
```

The option above applies to syntax validation only. For an approved execution,
select the guide files and label `axelor-crm-guide`; they are outside the current
CI globs. Running may persist supplied inputs, so use a dedicated suite and a
concrete approved scope. Run sequentially in a small disposable fixture and
retain exact IDs if cleanup stops. Neither a syntax pass nor the historical
two-case streak establishes reliability for the four-guide scope.
