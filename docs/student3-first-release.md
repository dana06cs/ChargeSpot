# Student 3: Reservation and Charging Test Record

**Recorded:** 11 December 2026  
**Branch:** `student3-reservation-link`  
**Scope:** Reservation, check-in, charging session, cost calculation, and demo payment handoff.

## Implementation checklist

| Requirement | Result | Notes |
|---|---|---|
| Reservation form from station details | Complete | The station details page passes the selected charger ID into the form. |
| Reservation validation and conflict prevention | Complete | Requires a future start and an end after the start; rejects overlapping active reservations for the same charger. |
| My Reservations and reservation ID | Complete | Shows the driver's reservation ID, station, charger, time, status, and available actions. |
| Modify and cancel | Complete | Rechecks conflicts on edits, limits changes to the booking owner, and frees cancelled slots. |
| Check-in | Complete | Uses a 15-minute window before and after the reservation start. |
| Charging session | Complete | Requires check-in, records start/end, simulates energy in 1 kWh increments, and limits one session per reservation. |
| Cost and payment handoff | Complete for demo | Cost is energy × price per kWh; completed sessions link to a payment page using the Session ID. Payment is simulated and does not charge real money. |
| Missed-booking expiry | Partial | Expiry runs when a reservation page or action is requested; there is no independent background checker. |
| Team First Release | Pending team integration | The feature branch is pushed, but the team must review/merge it and finalize the shared release notes and run instructions. |

## Automated test results

The tests use a fresh temporary SQLite database and do not use the shared project database.

Run from the repository root after installing `requirements.txt`:

```bash
python -m unittest discover -s tests -p 'test_student3_*.py' -v
```

Covered cases:

- Save a booking and show its ID in My Reservations.
- Reject overlapping bookings and overlapping edits; allow a non-conflicting edit.
- Prevent a different driver from editing or cancelling another driver's booking.
- Cancel a booking and allow its time slot to be booked again.
- Prevent starting a session before check-in; check in and start a session successfully.
- Add 2 kWh at 0.75 SAR/kWh, end the session, and verify the 1.50 SAR total.
- Record the demo payment against the same Session ID and amount.
- Expire a missed booking when the reservation page is next used.

**Recorded result:** All listed cases passed in an isolated end-to-end Flask test-client run. Browser walkthrough evidence was also captured using disposable demo accounts and a separate temporary database.

## Manual browser evidence checklist

For a team member repeating the demo, capture:

1. Station details with the **Reserve this charger** link.
2. Reservation form with the selected station/charger and chosen time.
3. My Reservations showing the Reservation ID and Confirmed status.
4. My Reservations after check-in, showing Checked In and Start charging.
5. Charging Session showing Session ID, energy, and total cost.
6. Payment Confirmation showing the amount and Session ID.

The browser demo's payment page clearly labels the payment as simulated. Do not enter real bank or card details.

## Release notes draft

### Included in Student 3's branch

- Charger-to-reservation navigation.
- Driver reservation creation, conflict checks, edit, cancellation, check-in, and reservation IDs.
- Simulated charging sessions, energy tracking, final cost calculation, and demo payment handoff.
- Isolated regression tests for the above flow.

### Known limitation and team follow-up

- Missed reservation expiry is request-triggered, not run by a background job.
- The full First Release still needs the team's integration review and final shared run instructions. The repository README's project-status paragraph should be reconciled by the team after integration; it currently describes driver services and reservations as under development.
