# Week 4 — Images, Offers & Notifications (CM Sprint 4)

**Sprint goal:** Sellers attach safe, processed photos to listings; buyers make offers that follow a strict state machine
(auto-closing when the item sells); both sides get notifications; users can block and report.

| | |
|---|---|
| Epic | E4 Images, offers & notifications |
| Estimated effort | ~55 hours (45 points + learning time) |
| Release at end | `v0.4.0` |
| Spec sections | §5.3, §5.5, §5.6, §6.1, §9, §13.1 |

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Object storage | buckets, keys, why not store images in Postgres or on the API server's disk | AWS S3 user guide intro |
| Presigned URLs | letting the browser upload directly with a time-limited, server-chosen permission | AWS docs "presigned POST" |
| RustFS | S3-compatible local stand-in; same SDK calls | RustFS docs (GitHub README) |
| Upload safety | trust decoded bytes not file extensions; EXIF/GPS stripping; size limits | OWASP File Upload Cheat Sheet |
| Background processing | why image processing runs in a worker; idempotent tasks; retries | Celery docs "Tasks" |
| Idempotency | doing the same operation twice has the same effect as once | — |
| Partial unique indexes | "only one OPEN offer per buyer per listing" enforced by the DB | postgresql.org/docs "Partial Indexes" |
| Cross-module transactions | listing service calls offer service in one transaction; atomicity | Django docs "Database transactions" |
| Race conditions | two accepts at once; how a unique index decides the winner | — |
| Notifications design | persisted vs ephemeral; fan-out; why messages aren't notifications | — |
| Email delivery | SMTP, async sending, failures | — |
| Blameless postmortems | timeline, root cause, action items | sre.google "Postmortem culture" |
| React file uploads | File API, FormData, upload progress, object URLs for preview | MDN "Using files from web applications" |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S4-01 | Story | Image upload slot with presigned POST | 5 | backend, media |
| S4-02 | Story | Finalize upload and image-processing worker | 5 | backend, media |
| S4-03 | Task | Staged-image cleanup job and presigned GET URLs | 2 | backend, media |
| S4-04 | Story | Frontend image uploader | 5 | frontend, media |
| S4-05 | Story | Create offers | 5 | backend |
| S4-06 | Story | Offer transitions: accept, decline, withdraw, cancel | 5 | backend |
| S4-07 | Story | Auto-close offers when a listing is sold or deleted | 3 | backend |
| S4-08 | Story | Notifications API and email notifications | 5 | backend |
| S4-09 | Story | Frontend offers and notifications | 5 | frontend |
| S4-10 | Story | Blocks and reports | 3 | backend, frontend, security |
| S4-11 | Task | Incident drill #1: worker killed during image processing + postmortem | 2 | process, learning |
| | | **Total** | **45** | |

### Acceptance criteria

**S4-01 — Image upload slot with presigned POST** (5 pts · spec: SPEC §9)
- [ ] POST /listings/{id}/images validates type/size/count; creates STAGED row; returns presigned POST bound to server key and size range
- [ ] Owner only; key format per SPEC
- [ ] Test with RustFS: upload succeeds within limits, fails over limit

**S4-02 — Finalize upload and image-processing worker** (5 pts · spec: SPEC §9)
- [ ] Finalize is idempotent: HEAD check, size match, PROCESSING, task scheduled after commit
- [ ] Worker decodes with Pillow, verifies checksum, strips metadata, writes thumb/medium WebP, marks READY
- [ ] Invalid image → REJECTED with reason and object deleted; deleted listing → cleanup
- [ ] Tests: valid JPEG, PNG with EXIF GPS (stripped), fake .jpg text file (rejected)

**S4-03 — Staged-image cleanup job and presigned GET URLs** (2 pts · spec: SPEC §9)
- [ ] Beat job deletes STAGED > 24 h after re-check
- [ ] Listing responses include only READY images with 15-min presigned GET URLs for variants

**S4-04 — Frontend image uploader** (5 pts · spec: SPEC §9)
- [ ] Select multiple images, upload directly to RustFS with progress, call finalize
- [ ] Show processing state until READY; reorder and delete
- [ ] Handles rejection messages

**S4-05 — Create offers** (5 pts · spec: SPEC §5.3)
- [ ] POST /offers enforces buyer ≠ seller, same campus, AVAILABLE listing, amount limits, not blocked
- [ ] Partial unique index: one OPEN offer per (listing, buyer); duplicate → 409
- [ ] OFFER_RECEIVED notification created in the same transaction

**S4-06 — Offer transitions: accept, decline, withdraw, cancel** (5 pts · spec: SPEC §5.3)
- [ ] Each transition checks actor role, current state, expected_version
- [ ] Partial unique index: at most one ACCEPTED per listing; concurrent accepts → one wins
- [ ] Notifications for the other party; table-driven transition tests

**S4-07 — Auto-close offers when a listing is sold or deleted** (3 pts · spec: SPEC §5.2, §5.3)
- [ ] Marking SOLD closes OPEN offers (LISTING_SOLD) in the same transaction
- [ ] Deleting closes OPEN and ACCEPTED offers (LISTING_DELETED)
- [ ] OFFER_CLOSED notifications created; test proves atomicity (failure rolls back both)

**S4-08 — Notifications API and email notifications** (5 pts · spec: SPEC §5.5)
- [ ] GET /notifications (cursor) and POST /notifications/read
- [ ] Email for OFFER_RECEIVED and OFFER_ACCEPTED when user setting on, via Celery after commit
- [ ] Recipient-only access (tested)

**S4-09 — Frontend offers and notifications** (5 pts · spec: SPEC §5.3, §5.5)
- [ ] Make-offer dialog on listing page; My Offers page with buyer/seller tabs; seller's offers on listing
- [ ] Transition buttons per role/state; stale-version handling
- [ ] Notification bell with unread count (polling every 30 s until Week 5)

**S4-10 — Blocks and reports** (3 pts · spec: SPEC §5.6)
- [ ] Block/unblock API and settings UI; blocked users cannot offer each other
- [ ] Report API + 'Report' buttons; reports visible and actionable in Django admin

**S4-11 — Incident drill #1: worker killed during image processing + postmortem** (2 pts · spec: SDLC §11)
- [ ] Kill worker mid-task, observe redelivery (acks_late) and idempotent result
- [ ] Postmortem written in docs/postmortems/

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S4-01 upload slot (presigned POST) → S4-02 finalize |
| 2 | S4-02 worker processing → S4-03 cleanup + presigned GET → S4-11 incident drill #1 |
| 3 | S4-04 frontend uploader |
| 4 | S4-05 create offers → S4-06 transitions |
| 5 | S4-07 auto-close → S4-08 notifications + email |
| 6 | S4-09 frontend offers/notifications → S4-10 blocks & reports |
| 7 | Buffer · demo · retro · `v0.4.0` · design doc draft for Week 5 (S5-01 can start early) |

---

## Break-it exercises

1. **Fake image:** rename a `.txt` file to `.jpg` and upload it. *Predict* where it gets rejected (not at the presign step).
2. **Location leak:** upload a phone photo with GPS EXIF. Download the `medium` variant and confirm metadata is gone.
3. **Lost finalize:** upload to RustFS but don't call finalize; call it twice later. Show idempotency.
4. **Key tampering:** try to upload to another user's object key with your presigned POST. Watch RustFS refuse.
5. **Double-click offer:** fire two identical offer requests in parallel. Exactly one OPEN offer exists — which layer
   stopped the second?
6. **Race to accept:** two concurrent accepts on different offers for the same listing. One gets 409. Explain why.
7. **Atomic close:** make the notification insert fail inside "mark SOLD". Confirm the listing status *and* offer
   closures roll back together.
8. **Incident drill #1** (S4-11): kill the worker mid-processing → write the postmortem.

---

## Explain-back quiz

1. Draw the image upload flow: browser, API, RustFS, worker. Who talks to whom, and when?
2. Why does the server choose the object key instead of the client?
3. Why validate images by decoding them instead of checking the content type?
4. What makes `process_listing_image` safe to run twice?
5. Walk through the offer state machine. Which transitions are system-only?
6. How does the database guarantee only one ACCEPTED offer per listing even under concurrent requests?
7. Why must "mark SOLD" and "close open offers" be in the same transaction?
8. Why are new chat messages *not* notifications?
9. What does blocking prevent, and why is its effect symmetric?
10. What were the root cause and action items in your first postmortem?

---

## Sprint review demo script
Upload 3 photos (one rejected), reorder them. Second user makes an offer → seller sees notification → accepts → marks
SOLD → other buyer's open offer shows CLOSED with notification. Block a user and show they can't offer.

## Exit criteria
- [ ] All Week 4 tickets Done; `v0.4.0` tagged; postmortem #1 written
- [ ] Quiz, journal, retro complete
