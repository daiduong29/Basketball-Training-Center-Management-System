# Software Requirements Specification (SRS)

### Zone Sport Center — Basketball Training Center Management System

| Field | Value |
| --- | --- |
| Document Version | v5.3 |
| Date | 15 December 2026 |
| Prepared By | Đỗ Huỳnh Đại Dương |
| Approved By | Pending center manager approval |
| Status | Draft for review |

**Version History**

| Version | Date | Updated By | Change Summary |
| --- | --- | --- | --- |
| 4.0 | 3 Dec 2026 | Project team | Internal Excel-replacement scope and monthly tuition baseline. |
| 4.1 | 4 Dec 2026 | Project team | English edition aligned with the supplied SRS template. |
| 4.2 | 4 Dec 2026 | Project team | Expanded role permissions, workflows, data rules and acceptance tests. |
| 5.2 | 14 Dec 2026 | Đỗ Huỳnh Đại Dương | Aligned this Markdown edition with attendance, coach permissions, class assignments, and Supabase. |

| 5.3 | 15 Dec 2026 | Đỗ Huỳnh Đại Dương | Updated tuition and capacity defaults, the Coach Today page, logout confirmation, reporting, and the status of the workbook cutover. |

The Markdown edition retains its earlier identifiers for unchanged sections. FR-18 covers attendance and FR-19 covers the Coach Today page in both editions.

## Contents

- 1. Introduction
- 2. Overall Description
- 3. Functional Requirements
- 4. Non-Functional Requirements
- 5. External Interface Requirements
- 6. Data Requirements
- 7. Requirements Traceability Matrix
- 8. Acceptance Criteria
- 9. Appendix

## 1. Introduction

### 1.1. Purpose

This Software Requirements Specification defines the internal web application that Zone Sport Center will use in place of its operational Excel workbook. It provides a baseline for the center manager, coaches, the development team, and the project assessors to agree on scope, implementation, and acceptance.

### 1.2. Scope

- The system covers internal accounts, student and coach records, class schedules, training groups, coach assignments, enrollments, attendance by session date, and monthly tuition tracking.

- Public registration, student and parent accounts, and online payment processing are outside the release scope. Staff and the project team handle workbook transfer and reconciliation during cutover.

- The center will maintain one shared roster and tuition record so staff can find contact details, confirm coach assignments, and check who has paid for a selected month without reconciling multiple workbook copies.

### 1.3. Definitions, Acronyms, and Abbreviations

| Term | Definition |
| --- | --- |
| Admin | Center manager with center-wide access. |
| Coach | Staff member with access to assigned groups or classes. |
| Billing month | Month for which tuition is due. The receipt date is stored separately. |
| Training group | Recreational subgroup classified by age and basketball skill. |
| SRS / FR / NFR | Software Requirements Specification / Functional Requirement / Non-Functional Requirement. |

### 1.4. References

Zone Sport Center SRS v4.0, dated 3 December 2026. Project sources include the Flask application, the Supabase SQL migrations, and the sample dataset in the project repository. The workbook supplied the first two recreational rosters. The app reads and writes operational records through Supabase PostgreSQL.

### 1.5. Document Overview

Sections 2 through 9 describe operating context, functional and non-functional requirements, interfaces, data, traceability, acceptance, and the initial class configuration.

## 2. Overall Description

### 2.1. Product Perspective

This standalone internal application replaces the center’s Excel workflow. Staff use a browser, Flask handles authorization and business rules, and a configured deployment reads and writes directly to the zone_sport_center schema on Supabase PostgreSQL. The JSON store supports demonstrations and automated tests. The Excel workbook is used to reconcile and transfer live records at cutover.

### 2.2. Product Functions

Manage internal accounts, student and coach profiles, classes and rosters. Assign coaches by group or class, record session attendance and monthly tuition received, and review collections and outstanding balances by class and month.

### 2.3. User Classes and Characteristics

| User Class | Responsibilities and Access | Technical Proficiency |
| --- | --- | --- |
| Admin | Maintains operational records, account access, assignments and tuition. Reviews center-wide attendance and financial summaries. | Routine Excel and web use |
| Coach | Manages eligible student placements, marks attendance, and records tuition as paid within assigned classes or groups. Maintains their own profile and password. | Routine web and phone use |

### 2.4. Operating Environment

- Staff use a current desktop or mobile browser. The manager typically works with roster and tuition tables on a computer. Coaches can refer to their assigned roster from a phone.

- The deployment requires a Flask application server and a network connection to the Supabase PostgreSQL project.

### 2.5. Design and Implementation Constraints

- The target implementation uses Python and Flask with PostgreSQL on Supabase. Database access is handled by the application server. Tuition is recorded in whole Vietnamese dong (VND).

- Access is restricted to center staff. Student contact numbers and tuition records are visible within the user’s assigned permissions.

- The initial release supports the six configured classes. Training-group placement relies on staff judgment about age and basketball skill.

### 2.6. Assumptions and Dependencies

The manager supplies the remaining cutover records, confirms the imported records, and maintains coach accounts. Staff assign students to age and skill groups. The configured U13 and U15 schedules appear in the appendix.

### 2.7. Common Business Rules

The rules apply across screens and server-side operations. Identifiers below connect each rule to the functional requirements and test evidence.

| Rule | Decision | Trace |
| --- | --- | --- |
| BR-01 | Only the manager and coaches have accounts. A protected request requires a valid session for an existing account. | FR-01, FR-02 |
| BR-02 | Admin has center-wide access. Coaches manage eligible records in assigned recreational groups or talent classes. The server applies the same permissions to menu actions and direct requests. | FR-02, FR-06 |
| BR-03 | Each recreational group belongs to one class. Small, Medium, and Large denote age and basketball skill groupings. A group may have multiple coaches from its class’s responsible coach list. | FR-04, FR-05 |
| BR-04 | U13 and U15 each have one responsible coach and one class roster. Group selection is unnecessary for talent enrollment. | FR-04, FR-05 |
| BR-05 | A student may have separate active enrollments in different classes. A second active enrollment for the same class is invalid. An in-class group transfer updates the existing enrollment. | FR-05 |
| BR-06 | The standard rates are VND 500,000 per month for recreational classes and VND 800,000 per month for talent classes. The stored amount due belongs to the charge, so later rate changes apply to later charges. | FR-07 |
| BR-07 | A charge is unique by student, class and billing month. The billing month identifies the obligation. The receipt date identifies when money was received. | FR-07, FR-08 |
| BR-08 | Tuition status is derived from a recorded charge: zero receipts means Unpaid for a positive charge, a positive balance remaining means Partially Paid, and a fully covered charge means Paid. | FR-08, FR-09 |
| BR-09 | A selected month with no corresponding charge shows Chưa đóng (Unpaid) on the class roster. Only saved charges contribute to receivables. | FR-06, FR-09 |
| BR-10 | Group transfers and withdrawals preserve existing charge history. Current coach visibility follows the authorized current roster. Admin can review historical charges for withdrawn enrollments. | FR-02, FR-05, FR-09 |
| BR-11 | Phone numbers are text and may be shared by siblings or family members. Use stable student identifiers when reconciling identities. | FR-03, FR-10 |
| BR-12 | Cash receipt recording records what the center has already received. Staff enter the amount received to date for the charge. Corrections must identify the exact charge and billing month. | FR-08 |
| BR-13 | Blank or ambiguous workbook cells are reviewed before cutover. An empty or inconsistent payment cell must not be interpreted as proven payment. | FR-10 |

| BR-14 | A class session is identified by class and date. A student has one attendance result per session. Results retain the group recorded at the time of marking. | FR-18 |
| BR-15 | New classes default to 40 places for recreational classes and 15 for talent classes. Admin can configure 1–50 places, subject to the current active enrollment count. | FR-04 |

### 2.8. Roles and Permissions Matrix

A coach’s access derives from the current assignment and the student’s active placement. The permission matrix applies whether a request starts from a menu, a bookmarked page or a direct resource link.

| Function | Admin | Coach | Access Boundary |
| --- | --- | --- | --- |
| Sign in and change own password | Allowed | Allowed | A valid session must match the current account. |
| Administer coach accounts | Center-wide | Denied | Account identity is separate from coach assignment. |
| Maintain student profiles | Center-wide read and write | Create during enrollment and edit through assigned rosters | A coach may edit a profile when all active placements are within their scope. |
| View schedules and rosters | All classes and groups | Assigned class or assigned group | Shared groups are visible to all assigned coaches. |
| Change student placement | Center-wide | Assigned classes or groups | A coach must manage both groups to transfer a student. |
| Configure class coach lists and assign groups | Center-wide | View assignments | Group assignment accepts coaches already on the class list. |
| View tuition status | Center-wide | Assigned roster status only | Monthly financial reports are Admin-only. |
| Create or record tuition | Center-wide | Mark as paid and record the receipt date from an assigned roster | Admin can enter amounts, including partial payments. |
| Attendance | View any class and date | View and record within assigned classes or groups | The server accepts attendance writes from coaches within their scope. |
| Access Excel transfer and reconciliation | Admin with project team | Denied | Live records are reconciled before cutover. |

Read scenarios for the approved classes

•  Phương Nhi sees the Small roster in the Saturday/Sunday afternoon class. Phúc Đạt and Minh Vương both see the Large roster in the same class.

•  Đại Dương can see the U13 talent roster from the class-level assignment and the Tuesday/Thursday Medium roster through a separate group assignment.

•  A staff member who changes roles or assignments requests data under the permissions in effect at the time of the next request.

## 3. Functional Requirements

Each requirement has a stable ID referenced by the traceability matrix and acceptance criteria.

### 3.1. Accounts and Access

**FR-01 — Staff sign-in and account access**

- Description. Provide internal sign-in, sign-out, and password changes. Let Admin manage coach access.

- Actors. Admin, Coach

- Input. Credentials or account change

- Output. Authorized session or updated account

- Precondition. Admin has issued the account.

- Postcondition. The user receives authorized access or the account change is saved.

- Main Flow

- Enter credentials and sign in.

- Show a confirmation when staff select Sign out. Staying keeps the session active. Confirming ends the session.

- Exceptions. Reject invalid credentials and expired sessions.

- Priority. High

**FR-02 — Enforce class and group permissions**

- Description. Limit coach access and operational changes to assigned classes and groups. Admin manages records across the center.

- Actors. Admin, Coach

- Input. User role, requested record, assignment

- Output. Authorized data or access denied

- Precondition. An authenticated session exists.

- Postcondition. The response contains only data permitted for that user.

- Main Flow

- Resolve the user’s active role and assignments.

- Check the requested record before returning or changing data.

- Exceptions. Reject out-of-scope URLs and coach requests to modify tuition.

- Priority. High

### 3.2. Students, Classes, and Enrollment

**FR-03 — Maintain student and coach records**

- Description. Let Admin create and update student and coach profiles and find students by ID, name, or phone.

- Actors. Admin

- Input. Profile data or search value

- Output. Updated profile or matching rows

- Precondition. Admin is signed in.

- Postcondition. Valid changes are stored and available in the relevant lists.

- Main Flow

- Open a profile or search the student directory.

- Edit and save valid profile data when required.

- Exceptions. Reject missing required fields and report duplicate IDs.

- Priority. High

**FR-04 — Configure classes and coach assignments**

- Description. Maintain class schedules, program types, tuition rates, and coach assignments.

- Actors. Admin

- Input. Class details, group, and assigned coach IDs

- Output. Updated class and assignments

- Precondition. Referenced coaches exist.

- Postcondition. Assigned coaches can access their corresponding rosters.

- Main Flow

- Select the class and update its schedule or group structure.

- Assign coaches to recreational groups or one coach to a talent class.

- Exceptions. Reject coaches outside the class list. Reassign the group before removing one of its current coaches from the class list.

- Priority. High

**FR-05 — Manage enrollment and group placement**

- Description. Place students in the appropriate class and recreational group. Support transfer and withdrawal.

- Actors. Admin and assigned Coach

- Input. Student, class, group if applicable, enrollment status

- Output. Updated enrollment

- Precondition. Student and class exist.

- Postcondition. Current rosters reflect the change and prior tuition remains available.

- Main Flow

- Select the student and class, then choose the group if required.

- Save the new enrollment or update the existing placement.

- Exceptions. Reject duplicate active enrollment or an invalid group.

- Priority. High

**FR-06 — View the operational roster**

- Description. Display the roster and tuition status for a selected class, group, and month.

- Actors. Admin, Coach

- Input. Class, group, billing month, search terms

- Output. Filtered roster

- Precondition. The account is authorized to view the selected scope.

- Postcondition. The displayed rows match filters and access limits.

- Main Flow

- Choose the class, group, or month.

- Review student names, contact numbers, coaches, and tuition status.

- Exceptions. Show a clear empty result and distinguish fees that have not been created.

- Priority. High

### 3.3. Monthly Tuition

**FR-07 — Create monthly tuition charges**

- Description. Create one charge per student, class, and month at the configured rate.

- Actors. Admin

- Input. Eligible enrollment and billing month

- Output. Monthly charge

- Precondition. The enrollment is eligible for that month.

- Postcondition. The charge stores the applicable rate and billing month.

- Main Flow

- Select the billing month and eligible enrollment.

- Create the charge using the class rate at creation time.

- Exceptions. Report a duplicate and preserve the existing charge.

- Priority. High

**FR-08 — Record and track tuition received**

- Description. Update the amount received and show Unpaid when nothing is received, Partially Paid when some tuition remains due, and Paid when the charge is covered.

- Actors. Admin and assigned Coach

- Input. Charge, amount received, receipt date, optional method and notes

- Output. Updated charge and outstanding amount

- Precondition. The enrollment is eligible for the selected month. The roster action can create the month’s charge when marking it paid.

- Postcondition. The new amount and status apply to that charge only.

- Main Flow

- Select the student’s charge for the correct month.

- Admin enters the amount received. A coach marks the charge paid in full from the assigned roster and records the receipt date.

- Exceptions. Reject amounts below zero or above the charge. A zero-fee charge is marked paid.

- Priority. High

**FR-09 — Summarize monthly tuition**

- Description. Show charges, collections, and outstanding balances by billing month and class.

- Actors. Admin

- Input. Billing month and optional class filter

- Output. Totals and unpaid or partially paid list

- Precondition. Admin is signed in.

- Postcondition. Totals match the filtered charges.

- Main Flow

- Choose the billing month and optionally a class.

- Show total charges, amount received, and outstanding amount.

- Exceptions. Show zero totals for an empty selection. Exclude charges from other months.

- Priority. High

### 3.4. Excel Cutover

**FR-10 — Transfer and reconcile the workbook**

- Description. Plan a one-time transfer of operational records from Excel and reconcile them before switching to the web application. This is a staff-led cutover activity outside the web interface.

- Actors. Admin, Project team

- Input. Center’s workbook and agreed column mapping

- Output. Validated records and reconciliation results

- Precondition. The center provides the workbook.

- Postcondition. The manager has checked counts and monthly totals against Excel.

- Main Flow

- Check rows for required fields, duplicates, and valid class references.

- Load valid records and reconcile class totals and monthly tuition.

- Exceptions. Report invalid rows by location and cause. Resolve discrepancies before sign-off.

- Priority. High

### 3.5. Detailed Use Cases and Activity Flows

The specifications below expand the functional requirements into staff workflows. Each use case identifies the actor, prerequisite, screen and server sequence, normal outcome, and exception behavior. Reference identifiers connect the use cases to the acceptance suite.

**UC-01 — Sign in, sign out, and manage access**

Requirements. FR-01, FR-02

Primary Actor and Trigger. Admin or Coach with an issued internal account.

Entry Conditions. The account exists. The browser can reach Flask. Initial role and enabled state are established by Admin.

Screen and Activity Flow. User opens sign-in → Flask validates the account and credential → Flask establishes the authorized session → browser opens the role-appropriate landing screen.

Main Scenario

1. The staff member enters a username and password.

2. Flask validates the supplied credentials and checks the current enabled state before creating a session.

3. The system loads the Admin workspace or the coach’s assigned roster. On sign-out, the session can no longer reach protected pages.

Alternate and Exception Paths

•  A wrong password or unknown username returns a generic sign-in error. No session is created.

•  If Admin disables a coach account, subsequent protected requests fail even when an earlier browser session still exists.

•  A signed-in user may change their own password after proving knowledge of the current one.

Exit Condition. Good credentials grant authorized access. An unauthenticated, disabled or signed-out session cannot read operational data.

Verification. AT-01, VT-01, VT-02

**UC-02 — Enforce coach access to assigned rosters**

Requirements. FR-02, FR-06

Primary Actor and Trigger. Coach Phương Nhi opens the Saturday/Sunday afternoon Small-group roster.

Entry Conditions. Phương Nhi is assigned to that group. The Small and Large groups each contain enrolled students.

Screen and Activity Flow. Coach requests a roster → Flask checks the role and live group assignment → PostgreSQL returns authorized rows → browser renders the roster.

Main Scenario

1. The coach selects a class, group and billing month from available options.

2. The server evaluates the requested scope using the current assignment and enrollment. Tuition status is included only for permitted rows.

3. The coach opens an allowed student detail from the roster. The same scope check applies to the detail request.

Alternate and Exception Paths

•  A forged group, student or class identifier is denied even if a user can guess it.

•  Shared access is valid for the two assigned Large-group coaches. It grants no tuition write permission.

•  When an assignment is removed, the next protected request is evaluated using the new assignment.

Exit Condition. All and only authorized students appear, with duplicates eliminated when a group has co-coaches.

Verification. AT-01, VT-03, VT-04

**UC-03 — Create and find a student record**

Requirements. FR-03

Primary Actor and Trigger. Admin registers a student using a full name and family contact number.

Entry Conditions. Admin is signed in and has the student’s identity and contact information.

Screen and Activity Flow. Admin fills profile → Flask validates fields → PostgreSQL saves the record → directory returns the student for name or phone search.

Main Scenario

1. Admin opens the students directory and creates a profile.

2. The form captures a stable student identifier, full name, contact phone and any operational note.

3. After the save succeeds, Admin locates the record by code, name or contact phone.

Alternate and Exception Paths

•  A missing mandatory field is highlighted and no incomplete student is inserted.

•  Two students may share a family phone. The directory shows both records so Admin can choose the correct student ID.

•  The form does not require date of birth or home address. Placement is recorded through the class and group selection.

Exit Condition. The new student can be found and the phone leading zero remains visible.

Verification. AT-02, VT-05, VT-06

**UC-04 — Maintain class schedule and coach assignments**

Requirements. FR-04, FR-02

Primary Actor and Trigger. Admin updates a recreational group or a talent class coaching assignment.

Entry Conditions. The class and coach records exist. Admin knows the assignment and intended schedule.

Screen and Activity Flow. Admin opens class → chooses program-specific assignment → Flask validates relationships → database commits → coach access uses the committed assignment.

Main Scenario

1. Admin opens the class and reviews its current schedule, type and fee.

2. For a recreational class, Admin selects the applicable group and its coach or coaches. For a talent class, Admin selects one class-level coach.

3. The system saves valid changes and shows the resulting assignments for review.

Alternate and Exception Paths

•  A coach or group that does not belong to the requested assignment context is rejected.

•  An assignment attempted twice must not duplicate a coach or produce duplicate students in the roster.

•  Unconfirmed U13 or U15 times stay visibly unconfirmed until the center provides them.

Exit Condition. The center’s six classes have the approved structure and each coach’s access reflects assignments.

Verification. AT-02, VT-07, VT-08

**UC-05 — Enroll, transfer, or withdraw a student**

Requirements. FR-05

Primary Actor and Trigger. Admin moves a student from Small to Medium within an eligible recreational class.

Entry Conditions. The student has an active enrollment. Both groups belong to the same recreational class.

Screen and Activity Flow. Admin selects current placement → chooses valid destination → database updates active placement → roster visibility changes → existing tuition remains linked.

Main Scenario

1. Admin opens the enrollment and reviews the current class and group.

2. Admin chooses the destination group and saves the placement change. For a withdrawal, Admin instead changes the active enrollment state.

3. The current roster reflects the new state. Any earlier charge remains available to Admin.

Alternate and Exception Paths

•  A new second active enrollment for the same class is rejected even if a different group is selected.

•  If the program is talent, a class placement is sufficient and no group is stored for that enrollment.

•  Invalid class/group combinations leave the existing enrollment unchanged.

Exit Condition. The student appears in the correct current roster and existing charges are retained.

Verification. AT-02, VT-09, VT-10

**UC-06 — View the selected-month operational roster**

Requirements. FR-06, FR-08

Primary Actor and Trigger. Admin or an assigned coach checks tuition status for a selected month.

Entry Conditions. The user has permission to read the class or group and a month is available for selection.

Screen and Activity Flow. Select class/group and month → resolve roster scope → join month-specific charges → derive status → display the operational roster.

Main Scenario

1. The user selects a class, group when applicable, and month.

2. The system lists full name, contact phone, selected class and group, assigned coaches, and that month’s tuition status.

3. The user narrows the list by available search fields. The result remains scoped to the current role and filters.

Alternate and Exception Paths

•  No matching enrollment shows an empty roster rather than a message implying everyone paid.

•  An enrollment with no saved charge in the selected month displays Chưa đóng (Unpaid).

•  Co-coaches appear in the same roster cell. A missing recreational group is a placement issue for Admin to resolve.

Exit Condition. Switching months changes tuition status according to month-specific records while preserving class scope.

Verification. AT-01, AT-03, VT-11, VT-12

**UC-07 — Create tuition for a billing month**

Requirements. FR-07

Primary Actor and Trigger. Admin creates December tuition for a student enrolled in a recreational class.

Entry Conditions. The enrollment is eligible for December and the class has a configured amount.

Screen and Activity Flow. Admin selects month and enrollment → system validates eligibility and unique charge key → PostgreSQL inserts the charge → roster shows Unpaid.

Main Scenario

1. Admin chooses December and verifies the relevant enrollment.

2. The system displays the class rate and identifies the target student, class and billing month.

3. On save, the database records the amount due and a starting received amount of zero.

Alternate and Exception Paths

•  If the same charge already exists, show the existing charge or a duplicate message without changing it.

•  A January charge is independent of the December record. The new month may use a newer configured rate.

•  An ineligible enrollment is rejected without creating a charge.

Exit Condition. Exactly one charge exists for the selected student, class and month.

Verification. AT-03, VT-13, VT-14

**UC-08 — Record a receipt or correct an amount**

Requirements. FR-08

Primary Actor and Trigger. Admin records tuition received for an existing charge.

Entry Conditions. Admin has identified the student, class, billing month, and amount received to date.

Screen and Activity Flow. Open charge → validate cumulative received amount and receipt date → update charge → derive balance and display status.

Main Scenario

1. Admin opens the charge and confirms its billing month and current amount received.

2. Admin enters the revised cumulative amount, the date the money was received, and any available payment method or note.

3. The system saves the correction and computes outstanding balance as amount due minus amount received.

Alternate and Exception Paths

•  A negative amount or an amount above the charge is rejected. The saved record remains intact.

•  Payment received in January may satisfy a December charge. The two dates stay distinct.

•  A zero-fee charge has no outstanding balance and is displayed as Paid.

Exit Condition. Only the selected charge changes. Unpaid, Partially Paid and Paid reflect the recorded amounts.

Verification. AT-03, VT-15, VT-16, VT-17

**UC-09 — Review monthly tuition totals**

Requirements. FR-09

Primary Actor and Trigger. Admin checks amounts charged, received and outstanding for a billing month.

Entry Conditions. Admin is signed in. Test records include different statuses and at least two months.

Screen and Activity Flow. Select filter → query charges by billing month and optional class → aggregate amounts → display totals and balances.

Main Scenario

1. Admin chooses the month and optionally a class.

2. The system displays sums for amount due, received and outstanding, and shows which charges still have a balance.

3. Admin compares the totals with the underlying rows while keeping the same filter.

Alternate and Exception Paths

•  A receipt dated in a different month still contributes to the selected billing month’s collections for that charge.

•  A month with no charge records returns zero totals. A missing charge can be flagged separately.

•  A coach cannot retrieve the Admin summary via a direct link.

Exit Condition. Displayed totals match the filtered charge set and the outstanding list is consistent with those totals.

Verification. AT-03, VT-18, VT-19

**UC-10 — Transfer the Excel workbook and reconcile totals**

Requirements. FR-10

Primary Actor and Trigger. Admin and the project team migrate confirmed Excel records.

Entry Conditions. The center supplies a retained workbook copy and agrees the source column mapping.

Screen and Activity Flow. Preserve workbook → map and validate → review exceptions → import accepted rows → reconcile → manager signs off.

Main Scenario

1. Identify source sheets, class labels, student identifiers and tuition columns. Preserve phone values as text.

2. Review duplicate identities, ambiguous months, missing fields, and invalid class or group references. Confirm ambiguous rows with Admin.

3. Load accepted records into the target environment. Reconcile student counts by class and financial totals by month before release.

Alternate and Exception Paths

•  An ambiguous student match or blank payment value is held for review. It is not silently converted to a paid record.

•  An interrupted run must not leave untraceable partial or duplicate load results. Reconcile any successful batches before retry.

•  If counts or totals differ, document the source rows and cause before manager approval.

Exit Condition. Source and target totals reconcile or differences have documented resolutions accepted by Admin.

Verification. AT-04, VT-20, VT-21

### 3.6. Session Attendance

**FR-18 — Record and review session attendance**

A coach selects a class and session date in **Điểm danh**, opens the assigned roster, and records Present (Có mặt), Excused absence (Vắng có phép), or Unexcused absence (Vắng không phép). Blank entries remain unmarked. The coach saves the results and can reopen a recorded date to review or correct them.

Admin can view any class and date, including earlier recorded sessions. The server rejects Admin attendance submissions, out-of-scope coach submissions, and dates after today. Repeated saves update the existing student result for the class and date. A stale edit that would overwrite a more recent result is rejected.

**UC-18 — Record and review attendance**

1. The coach selects a class and a session date. Flask returns eligible students within the coach’s assignments.
2. The coach selects statuses and saves the session. PostgreSQL stores each marked student’s result with the group in effect when the record is created.
3. Admin opens the same class and date and reviews the saved results and the counts by status.

### 3.7. Coach Today Page

**FR-19 — View the daily coach overview**

After sign-in, a coach opens Hôm nay (Today) at /dashboard. The page lists scheduled classes for the current day, the time and assigned groups, and the number of students marked out of the assigned attendance roster. The coach can open the roster or that day’s attendance directly. When no classes are scheduled, the page shows an empty state and preserves access to assigned classes.

For the current billing month, the page counts students paid in full and students not paid in full in the coach’s assigned classes or groups. A partial receipt or an enrollment without a saved charge is counted as not paid in full. Opening the page reads the latest saved records. The link opens the class roster for the same billing month.

## 4. Non-Functional Requirements

### 4.1. Performance

- NFR-01 — Proposed acceptance target: the roster and monthly tuition pages should load within 2 seconds for 95% of requests under the agreed test setup.

- The initial test uses up to eight simultaneous staff sessions, representing one manager and seven coaches. Confirm this target with the center before formal acceptance.

### 4.2. Security

- NFR-02 — The server shall enforce role and assignment checks for every protected read and write, including requests sent directly to application URLs.

- NFR-03 — Use HTTPS for browser traffic and encrypted PostgreSQL connections. Store password hashes and keep database credentials in server configuration.

- Restrict access to phone numbers and tuition records to the roles and assignments listed in Section 2.3.

### 4.3. Scalability

NFR-04 — Admin shall be able to add classes, groups, and billing months through ordinary management workflows without a schema change.

### 4.4. Reliability and Availability

- NFR-05 — Related database updates shall commit together or roll back together if any part fails.

- Keep a pre-cutover copy of the workbook and demonstrate a database backup and restore before production acceptance. The center will confirm the ongoing backup schedule and retention period.

### 4.5. Maintainability

NFR-06 — Version database migrations and document deployment settings, role setup, and verification steps in the project repository.

### 4.6. Compatibility

NFR-07 — Verify the primary workflows on current Chrome and Edge desktop versions and verify the coach roster in a mobile browser.

### 4.7. Usability

NFR-08 — Use clear table headings and filters. Show tuition statuses as text. Preserve the leading zero in contact numbers and display money in VND.

### 4.8. Quality Verification and Evidence

Capture the environment and observed outcome for each check before marking the requirement verified. Formal performance and retention targets remain subject to the center’s approval.

| Quality Attribute | Verification Method | Evidence or Pass Condition |
| --- | --- | --- |
| Performance | Run the roster and monthly summary under the proposed eight-session workload using the agreed fixture. Record data size, browser, server region, sample count and percentile. | Confirm the measured target with the center. Separate application latency from repeatable test setup assumptions. |
| Authorization | Cover menu visibility, protected routes and direct identifier requests. Include disabled account, separate group, shared group and coach write rejection. | A successful sign-in never substitutes for assignment checks. |
| Integrity | Exercise failed validation, duplicate charge creation and an interrupted write. Read the database through the normal workflow after each result. | Failed operations preserve the prior record. Successful operations have a single committed result. |
| Recovery | Restore a backup into an isolated database and verify class counts, tuition amounts and relationships. | Record the restoration procedure and evidence. Confirm the production backup schedule separately. |
| Client usability | Verify name accents, leading zeroes, mobile roster navigation and clearly labeled status. | A coach can identify student, class, month and tuition state from the roster without interpreting color. |
| Operations | Verify deployment documentation for setup, migrations and configuration. Check that routine future month and class records can be created. | Record any implementation gaps as open acceptance items. |

## 5. External Interface Requirements

### 5.1. User Interfaces

Provide sign-in, Admin directories and reports, assigned coach rosters, and attendance for both roles. Staff add students from the class details page. The roster shows full name, contact phone, class, group where applicable, assigned coach or coaches, and tuition status for the selected month.

### 5.2. Hardware Interfaces

Staff interact with the system through a computer or phone with internet access. The application requires no dedicated hardware or payment terminal integration.

### 5.3. Software Interfaces

Flask uses PostgreSQL on Supabase for application data. The center’s Excel workbook supplies cutover records. Admin records receipt amounts after the center receives funds. Assigned coaches can mark an eligible charge as paid and record the receipt date.

### 5.4. Communication Interfaces

The browser communicates with Flask over HTTPS. Flask connects to the database using the PostgreSQL protocol over TLS.

### 5.5. Screen Specifications

Each screen describes the information and behavior the release must expose. Role checks apply throughout screen navigation and server requests.

| Screen and Scope | Primary Fields and Actions | Response and Edge Cases |
| --- | --- | --- |
| WS-01 — Sign-in and account controls / Both roles | Username and password fields, submit action, sign-out confirmation and change-password actions. | Invalid credentials get a generic message. An expired session returns the user to sign-in. The secret fields are masked. |
| WS-02 — Student and coach directories / Admin | List, search by student code, name or contact phone, profile form, clear save outcome. | Show field errors beside the affected fields. Keep the search filter when returning to the directory. Phone values retain their original leading zero. |
| WS-03 — Classes and group assignments / Admin | Class name, program, schedule, fee, groups and assigned coaches. | Show the existing assignment before edits. A talent class selects one coach. A recreational group may select more than one qualified coach. |
| WS-04 — Enrollment and transfer / Admin and assigned Coach | Student, class, group, and save feedback. | Require a group for recreational enrollment. Limit a coach’s transfer to groups they manage. The same-class transfer keeps one active enrollment. |
| WS-05 — Filtered roster / Admin and assigned Coach | Month, class, group and search filters. Columns for full name, contact phone, class, group, coach names and tuition status. | Show an explicit empty state. Show Chưa đóng when there is no saved charge or the saved charge has a zero receipt. On a phone, class and month remain identifiable while viewing the roster. |
| WS-06 — Tuition charge and receipt / Admin | Student or class, billing month, amount due, amount received to date, receipt date, optional payment method and note. | Show the target month before save. Invalid amounts identify the offending field. Balance and status reflect the committed record. |
| WS-07 — Monthly tuition summary / Admin | Billing month, class filter, expected fee, amount received, outstanding amount and count by status. | Display the billing month beside totals. A zero-row result shows zero totals. Refreshing cannot create charges. |
| WS-08 — Planned cutover reconciliation / Admin with project team | Workbook source, validation results, mapped records, counts by class and tuition totals by month. | The project team prepares the reconciliation record outside the web interface. |
| WS-09 — Attendance / Admin and assigned Coach | Class, date, saved sessions, student results and status counts. | Admin reviews results. Coaches save only rows in assigned classes or groups. The calendar restricts dates to today or earlier. |
| WS-10 — Coach Today / Assigned Coach | Scheduled classes, times, groups, attendance progress and monthly tuition counts. | Open attendance or the matching class roster. Show an empty state when there is no class today. |

### 5.6. Entry Validation and Feedback

Preserve the selected class, group, and month when validation fails. Display a clear message related to the field or operation in question while retaining the previously saved database state.

| Field or Operation | Boundary Example | Expected Behavior |
| --- | --- | --- |
| Full name | Blank and padded input | Trim outer whitespace, preserve spelling and diacritics, require a visible name. |
| Contact phone | Leading zero or shared number | Store as text. Allow a family contact number on more than one student. |
| Class and group | Group belongs to a different class | Reject before saving placement. Keep the previous placement. |
| Active enrollment | Second active student/class pairing | Reject the duplicate regardless of requested group. |
| Billing month | Missing or out-of-format value | Require a year and month. Keep the receipt date independent. |
| Receipt amount | Negative, fractional, or above the charge | Reject with a field-level error. Keep previous values. |
| No charge | Roster row exists without selected-month charge | Show Chưa đóng (Unpaid) on the roster and omit the row from receivable sums. |
| Request scope | Coach requests a class, group or student outside assignments | Reject at the server without returning the protected data. |
| Import row | Unknown class, invalid reference, ambiguous match | Report sheet and row, explain the issue, and hold unresolved data for review. |

## 6. Data Requirements

### 6.1. Entity–Relationship Overview

The relationships below describe the target PostgreSQL model. Each arrow runs from a parent record to its related records.

Student (1) → Enrollment (0..*) ← (1) Class

Class (1) → Training Group (0..*) → Group Assignment (0..*) ← (1) Coach

Class (1) → Class Coach (0..*) ← (1) Coach

Student (1) → Attendance (0..*) ← (1) Class

Student (1) → Monthly Tuition (0..*) ← (1) Class

### 6.2. Data Dictionary

| Entity | Key Attributes | Data Type | Constraints |
| --- | --- | --- | --- |
| Account and coach | Username, password hash, role, coach profile | Text, reference | Unique username. Role is Admin or Coach. |
| Student | Student ID, full name, contact phone, status, notes | Text | Unique ID. Phone keeps leading zero. No date of birth or address fields. |
| Class | Name, program, schedule, fee, lead coach | Text, integer, reference | One responsible coach for each talent class. |
| Training group and assignment | Class, group label, coach | References, text | Group belongs to a recreational class. Multiple coaches may share a group. |
| Enrollment | Student, class, group, start date, status | References, date, text | One active enrollment per student and class. Group is required for recreational placement. |
| Class coach | class_id, coach_id | References | Composite key. Group assignments must reference a coach on the class list. |
| Attendance | class_id, student_id, date, status, group_code | References, date, text | Unique per class, date and student. The group is optional for classes without groups and is retained with the recorded result. |
| Monthly tuition | Student, class, billing month, fee, amount received, receipt date | References, date, integer | Unique per student, class, and billing month. Amount received is between zero and the fee. |

### 6.3. Data Storage and Lifecycle

Preserve historical tuition when a student changes group or withdraws. Retain the original workbook for cutover reconciliation. The center manager will approve operational retention and archival periods before production use.

### 6.4. Field-Level Validation and Derived Status

| Record | Field | Type | Validation |
| --- | --- | --- | --- |
| Student | Student code, full name | Text | Both required for identification. Code is stable and unique. Preserve spelling and diacritics. |
| Student | Contact phone | Text | Required for the operational roster. Preserve a leading zero. Family members may share it. |
| Coach account | Username, role, credential hash | Text / enumerated role | Username is unique under the app’s account matching rule. Never display a stored hash. |
| Coach assignment | Class, group, coach | References | Referenced group must belong to the selected class. A duplicate assignment must not create duplicate roster rows. |
| Class | Program, monthly rate, timetable | Text / whole VND | Standard fees are VND 500,000 and VND 800,000. Default capacities are 40 and 15. Unknown schedules are recorded as pending confirmation. |
| Training group | Class, group label | Reference / text | Label is interpreted within its class. Only recreational classes use groups. |
| Enrollment | Student, class, current group, status | References / status | One active relationship per student and class. Withdrawals retain related charges. |
| Monthly charge | Billing month, amount due, received to date | Month / whole VND | Unique student–class–month. Zero ≤ received ≤ amount due. |
| Monthly charge | Receipt date, method and note | Date / text | Receipt date is separate from billing month. An unrecorded date or method is left blank. |
| Roster projection | Placement, assigned coaches, selected-month status | Derived row | One row per eligible enrollment. Multiple assigned coaches are displayed in the same row. |

Tuition State and Balance Examples

| Condition | Example Inputs | Display Status | Outstanding |
| --- | --- | --- | --- |
| No charge | No record for student, class and month | Unpaid | Excluded |
| Positive charge, zero received | 500,000 due and 0 received | Unpaid | 500,000 VND |
| Partial receipt | 500,000 due and 300,000 received | Partially Paid | 200,000 VND |
| Full receipt | 500,000 due and 500,000 received | Paid | 0 VND |
| Zero fee | 0 due and 0 received | Paid | 0 VND |

The roster is anchored to authorized enrollments and can display an enrollment with no charge for the selected month. The Admin summary is anchored to posted monthly charges and sums only records matching its billing month, data scope, class, status and search filters. The annual report groups actual receipts by recorded receipt date.

### 6.5. Worked Monthly Tuition Example

The sample below illustrates billing-month accounting. The receipt in January belongs to the December obligation. Student codes are illustrative and are unrelated to live workbook records.

| Student | Class Type | Billing Month | Amount Due | Received | Balance |
| --- | --- | --- | --- | --- | --- |
| EX-01 | Recreational | December | 500,000 | 500,000 | 0 |
| EX-02 | Recreational | December | 500,000 | 300,000 | 200,000 |
| EX-03 | Talent | December | 800,000 | 0 | 800,000 |
| Total | All | December | 1,800,000 | 800,000 | 1,000,000 |

From this set, December has one paid, one partially paid and one unpaid charge. A fourth student with no December charge remains visible as Chưa đóng (Unpaid) on an authorized roster and does not add to these totals.

## 7. Requirements Traceability Matrix

| Req. ID | Requirement | Business Need | Acceptance Test | Status |
| --- | --- | --- | --- | --- |
| FR-01 | Internal staff accounts | Restricted workspace | AT-01 | Pending |
| FR-02 | Role and assignment checks | Protect internal records | AT-01 | Pending |
| FR-03 | Maintain profiles | Shared contact list | AT-02 | Pending |
| FR-04 | Maintain class assignments | Coach coverage | AT-02 | Pending |
| FR-05 | Manage enrollments | Accurate rosters | AT-02 | Pending |
| FR-06 | View filtered roster | Replace Excel lookups | AT-01, AT-02, AT-03 | Pending |
| FR-07 | Create monthly charges | Track recurring tuition | AT-03 | Pending |
| FR-08 | Record tuition received | Track who has paid | AT-03 | Pending |
| FR-09 | Summarize fees by month | Review collections | AT-03 | Pending |
| FR-10 | Reconcile Excel cutover | Transfer live records | AT-04 | Workbook and reconciliation pending |
| FR-18 | Record and review attendance | Session results and group history | AT-07, VT-25 | Automated permission and save checks passed |
| FR-19 | View the Coach Today page | Daily classes, attendance and tuition | AT-08, VT-26 | Automated scope and billing-month checks passed |
| NFR-01 | Response time target | Usable staff workflow | AT-05 | Pending |
| NFR-02 | Server-side authorization | Protect records | AT-01, AT-05 | Pending |
| NFR-03 | Encrypted access and credentials | Protect data in transit | AT-05 | Pending |
| NFR-04 | Add groups and months | Routine growth | AT-06 | Pending |
| NFR-05 | Atomic updates and recovery | Avoid lost or partial records | AT-05 | Pending |
| NFR-06 | Versioned migrations and deployment notes | Maintain the system | AT-06 | Pending |
| NFR-07 | Supported browsers | Desktop and mobile access | AT-05 | Pending |
| NFR-08 | Legible data and status | Ease of use | AT-02, AT-03, AT-06 | Pending |

### 7.1. Use Case and Detailed Test Cross-Reference

| Use Case | Requirement ID | Verification |
| --- | --- | --- |
| UC-01 | FR-01, FR-02 | AT-01, VT-01, VT-02 |
| UC-02 | FR-02, FR-06 | AT-01, VT-03, VT-04 |
| UC-03 | FR-03 | AT-02, VT-05, VT-06 |
| UC-04 | FR-04, FR-02 | AT-02, VT-07, VT-08 |
| UC-05 | FR-05 | AT-02, VT-09, VT-10 |
| UC-06 | FR-06, FR-08 | AT-01, AT-03, VT-11, VT-12 |
| UC-07 | FR-07 | AT-03, VT-13, VT-14 |
| UC-08 | FR-08 | AT-03, VT-15, VT-16, VT-17 |
| UC-09 | FR-09 | AT-03, VT-18, VT-19 |
| UC-10 | FR-10 | AT-04, VT-20, VT-21 |
| UC-18 | FR-18 | AT-07, VT-25 |

## 8. Acceptance Criteria

The current build uses Supabase PostgreSQL when configured. The 26 automated application tests passed on isolated JSON data. A separate Supabase transaction verified attendance persistence and was rolled back. The center manager reviews the final workbook reconciliation and operational acceptance.

**AT-01 — Staff access**

Confirm that Admin can manage records and that Phương Nhi can view the Small group on Saturday/Sunday afternoons. The server rejects out-of-scope requests. Confirm that the same coach can mark a Small-group student’s tuition paid from the roster.

**AT-02 — Configuration and enrollment**

Verify all six classes and coach assignments against the appendix. Search by full name and a phone beginning with zero. Verify group placement, duplicate prevention, and a transfer that retains prior tuition.

**AT-03 — Monthly tuition**

Create December and January charges for the same student and class. Reject a second December charge. Confirm zero, partial, and full payment states. Verify that a receipt date in January can apply to the December charge and that totals match the selected billing month.

**AT-04 — Excel cutover**

Reconcile enrollment counts by class and tuition totals by month. Verify an invalid row is reported and confirm a post-cutover edit appears in the web roster.

**AT-05 — Deployment and quality**

Verify protected routes, encrypted connections, rollback on a failed update, backup restoration, and the agreed browser and performance checks. Verify the attendance calendar and status labels on desktop and mobile.

**AT-06 — Expansion and maintenance**

Add a group and a later billing month without a schema change. Review migrations and deployment instructions and verify that tuition status remains readable without relying on color.

**AT-07 — Session attendance**

Have a coach save an assigned roster for one date and verify that Admin can see the results for the same class and date. Confirm that Admin submissions and a coach submission for another group are rejected. Transfer a student, then verify that the earlier attendance retains its original group.

**AT-08 — Coach Today page and logout confirmation**

Verify that the coach sees scheduled classes and scoped attendance and tuition counts. Open the linked roster for the same billing month. Cancel sign-out, then repeat and confirm sign-out.

### 8.1. Detailed Verification Catalog

The test catalog defines inputs and expected results for repeatable acceptance. Results are pending until executed on the proposed release against a controlled data set. Test phone numbers and tuition figures are illustrative.

### 8.1.1. Access and isolation

Test Setup. Use the configured staff roles and two recreational groups. Create disposable test accounts or use approved test accounts. Keep the dataset separate from live tuition.

**VT-01 — Sign in and sign out**

Trace. FR-01

Action. Sign in as Admin with valid credentials. Open the directory, sign out, then revisit its protected URL.

Expected Result. Admin reaches the directory before sign-out. After sign-out the page requires authentication.

**VT-02 — Invalid or disabled login**

Trace. FR-01, NFR-02

Action. Try an incorrect password. Disable a coach account while its test session is open and request the roster again.

Expected Result. No session is issued for invalid credentials. The disabled session no longer receives protected data.

**VT-03 — Coach scope by group**

Trace. FR-02, FR-06

Action. As Phương Nhi, open the Saturday/Sunday afternoon Small roster, then request the Large roster and another group’s student ID.

Expected Result. The Small roster is available. Unassigned records are denied without revealing student details.

**VT-04 — Shared group and scoped tuition access**

Trace. FR-02, FR-04

Action. Open the Saturday/Sunday afternoon Large roster as Phúc Đạt and Minh Vương. Mark an assigned student's tuition as paid, then attempt the same action for a student outside both coaches' groups.

Expected Result. Both coaches see the same Large roster. The assigned tuition receipt saves. The server rejects the out-of-scope operation.

### 8.1.2. Records and assignment

Test Setup. Use distinct test identities and include two students that share a family contact number.

**VT-05 — Student identity and leading zero**

Trace. FR-03, NFR-08

Action. Save a full name containing diacritics and contact phone 0901234567. Search by name and by the phone.

Expected Result. Both searches find the original record. The displayed and stored phone retains the leading zero.

**VT-06 — Shared household contact**

Trace. FR-03

Action. Create two students with separate IDs and the same phone. Create another record with a blank name.

Expected Result. Both valid students remain distinct. The incomplete record is rejected with a field-level error.

**VT-07 — Initial classes and co-coaches**

Trace. FR-04

Action. Compare all six classes against the appendix. Verify the two coaches in Large on Saturday/Sunday afternoons.

Expected Result. The class list, rates, program types, and named assignments agree with the approved fixture.

**VT-08 — Talent coach cardinality**

Trace. FR-04

Action. Inspect U13 and U15. Attempt to assign a second class-level coach to a talent class.

Expected Result. Each class has its approved coach. The invalid update does not change the current assignment.

### 8.1.3. Enrollment and roster

Test Setup. Use an active recreational enrollment, a talent enrollment, and a tuition record for only one of two months.

**VT-09 — Duplicate and wrong-group rejection**

Trace. FR-05

Action. Try to enroll a student for a second time in the same class, then choose a group belonging to another class.

Expected Result. Both attempts fail with a clear reason. The active roster still has one valid enrollment.

**VT-10 — Transfer with earlier tuition**

Trace. FR-05

Action. Move a student from Small to Medium in a class with both groups. Withdraw the student after checking the current roster.

Expected Result. Current lists reflect each change. The earlier tuition charge remains accessible to Admin.

**VT-11 — Missing charge is visible**

Trace. FR-06, FR-07

Action. View an enrolled student with a December charge and no January charge. Change the month filter.

Expected Result. December shows its stored charge status. January displays Chưa đóng (Unpaid). No January receivable is created.

**VT-12 — Empty result and combined coach names**

Trace. FR-06, NFR-08

Action. Filter to an empty group and then open the Large roster of the Saturday/Sunday afternoon class.

Expected Result. The empty view is clearly identified. Each eligible learner appears once with both assigned coach names.

### 8.1.4. Monthly charge and receipt

Test Setup. Use December and January records for the same student and separate recreational and talent fees.

**VT-13 — One charge per month**

Trace. FR-07

Action. Create December, repeat December, then create January for the same student and class.

Expected Result. There are two charges, one per month. The first charge remains unchanged after the duplicate attempt.

**VT-14 — Rate and historical amount**

Trace. FR-07

Action. Create one recreational and one talent charge at the initial rates. Confirm that an administrative rate change does not rewrite an existing charge.

Expected Result. Existing charges retain their original stored amounts. A new applicable charge uses the current configured rate.

**VT-15 — Payment status transitions**

Trace. FR-08, NFR-08

Action. Use an 800,000 VND charge and record 0, 300,000 and 800,000 VND in sequence.

Expected Result. Statuses are Unpaid, Partially Paid and Paid. Outstanding amounts are 800,000, 500,000 and 0 VND.

**VT-16 — Billing month and receipt date**

Trace. FR-08, FR-09

Action. Record a 5 January receipt for a December charge and inspect both months.

Expected Result. The receipt date remains 5 January. The change affects December’s charge and summary only.

**VT-17 — Invalid amount does not overwrite**

Trace. FR-08, NFR-05

Action. Submit a negative amount and a whole-VND amount above the charge. Read the saved charge again.

Expected Result. Both submissions fail. The previous amount and state are preserved.

### 8.1.5. Summary and Excel cutover

Test Setup. Use a reconciliation fixture with a partial payment, a paid charge, an unpaid charge and a missing month.

**VT-18 — Monthly totals reconcile**

Trace. FR-09

Action. Enter charges of 500,000, 500,000 and 800,000 VND with 500,000, 300,000 and 0 VND received.

Expected Result. Amount due is VND 1,800,000. Received is VND 800,000. Outstanding is VND 1,000,000.

**VT-19 — Class filter and empty periods**

Trace. FR-09

Action. Apply the selected class filter. Select a month with no charges and attempt to open the summary as Coach.

Expected Result. Totals reflect the filtered charges. Empty month totals equal zero. Coach access is denied.

**VT-20 — Workbook validation and mapping**

Trace. FR-10

Action. Use a workbook fixture containing a valid row, unknown class, blank month and ambiguous student identity.

Expected Result. Invalid rows have source location and reason. Valid phone text, class IDs and confirmed months survive mapping.

**VT-21 — Reconcile and cut over**

Trace. FR-10, NFR-05

Action. Compare source and target counts by class and tuition amounts by month, resolve exceptions, then edit one student on the web.

Expected Result. Reconciliation matches accepted source values. The later edit appears in the web roster.

### 8.1.6. Deployment and release quality

Test Setup. Execute against the proposed Flask and PostgreSQL release. Record observed results and environment details.

**VT-22 — Availability, restore and atomic changes**

Trace. NFR-03, NFR-05

Action. Verify HTTPS and an encrypted database connection. Force failure inside a test write involving related records. Restore a pre-test database backup in an isolated environment.

Expected Result. No partial operation persists. The restoration opens with the expected classes, roster counts and monthly tuition totals.

**VT-23 — Supported browsers and measured response**

Trace. NFR-01, NFR-07, NFR-08

Action. Use current Chrome and Edge desktop builds and a mobile browser. Exercise staffed workflows under the agreed load and read statuses without relying on color.

Expected Result. Roster and tuition are usable. Measured results and browser versions are recorded against the agreed target.

**VT-24 — Maintenance and migrations**

Trace. NFR-04, NFR-06, AT-05

Action. Review setup and migration instructions. Add an allowed class or group and a later billing month. Verify that the saved class, group and billing month can be reopened.

Expected Result. The ordinary operation requires no schema change.

**VT-25 — Attendance scope and repeat saves**

Trace. FR-18, AT-07, test_attendance_scopes_coach_and_admin_to_their_roles.

Action. Save and correct an assigned student’s attendance, retry a stale edit, and submit a student from another group. Review the saved session as Admin.

Expected result. One row per student and session, preserved group history, rejected stale and out-of-scope writes, and Admin read access.

**VT-26 — Daily overview, receipt data and charge filters**

Trace. FR-19, AT-08, FR-09.

Action. Open Today as a coach with both assigned and unassigned students. Move an assigned receipt into the selected billing month and reopen the page. As Admin, filter the tuition list by status.

Expected Result. Only assigned students are counted in the current month. Admin totals match the filtered charges. Missing receipt dates and methods remain blank.

### 8.2. Acceptance Evidence and Open Conditions

The manager reviews the actual outputs from the controlled environment, the approved workbook reconciliation, and the final access setup. Record a pass, fail, or outstanding decision for each relevant test and requirement before approving the release.

| Item | Current Baseline | Evidence Required |
| --- | --- | --- |
| PostgreSQL connection | Flask reads and writes configured Supabase data. Migrations through 20261214000600 cover attendance groups, sample records, rates and capacities. | Verify the deployed connection and accepted sample operations. |
| Attendance | Role-based attendance is implemented and covered by automated tests. | Obtain center acceptance on the final operational dataset. |
| Live workbook | The two weekday afternoon classes have 38 imported roster entries. Other rosters retain sample records. | Validate the outstanding workbook sources before center-wide reconciliation. |
| Account readiness | Coach assignments are known. Availability of production user accounts is a deployment check. | Provision and test access with approved center credentials. |
| Scheduling | The six class schedules are configured. | Confirm the published timetable with the center. |
| Operational policy | Group age/skill thresholds, retention and the response-time target require center confirmation. | Record decisions before they are enforced or used for formal acceptance. |

## 9. Appendix

- Deployment overview — Staff browser → Flask application → Supabase PostgreSQL.

- Initial class configuration is specified in the schedule below.

| Class | Schedule | Coach Assignment | Monthly Fee | Capacity |
| --- | --- | --- | --- | --- |
| Recreational T2–T4 | Monday and Wednesday, 17:30–19:00 | Small: Đại Dương. Large: Phước Mẫn. | 500,000 VND | 40 |
| Recreational T3–T5 | Tuesday and Thursday, 17:30–19:00 | Small: Phước Mẫn. Medium: Đại Dương. Large: Nhật Hào. | 500,000 VND | 40 |
| Recreational T7–CN (AM) | Saturday and Sunday, 07:30–09:00 | Small: Đại Dương. Large: Phúc Đạt. | 500,000 VND | 40 |
| Recreational T7–CN (PM) | Saturday and Sunday, 17:30–19:00 | Small: Phương Nhi. Medium: Huy Phương. Large: Phúc Đạt and Minh Vương. | 500,000 VND | 40 |
| Talent U13 | Tuesday, Thursday and Saturday, 19:00–20:30 | Đại Dương (whole class). | 800,000 VND | 15 |
| Talent U15 | Monday, Wednesday and Friday, 19:00–20:30 | Phúc Đạt (whole class). | 800,000 VND | 15 |

- Recreational groups are assigned by age and basketball skill. The center has not specified numerical age cutoffs or skill thresholds for Small, Medium, and Large.

### 9.1. Staff Workflow Diagrams

The [diagrams.net file](Zone_Sport_Center_SRS_Diagrams.drawio) includes the current ERD and the attendance workflow. The [Word edition](SRS_Zone_Sport_Center.docx) includes current Coach and Admin attendance screenshots.

**Figure A-1. Coach Roster Request**

| Stage | Staff and screen | Application and data |
| --- | --- | --- |
| 1. Open | Coach signs in and selects a class, group and billing month. | Flask resolves the staff account and looks up current assignments. |
| 2. Authorize | Browser submits the selected identifiers. | Flask verifies that the requested scope belongs to the coach. An unauthorized request stops here. |
| 3. Read | The coach waits for the permitted roster. | PostgreSQL returns eligible enrollments and tuition status for the requested month. |
| 4. Display | Roster shows student contacts, scope and the month selected. | Group coach names are combined into each row. A missing charge is shown as Chưa đóng. |

**Figure A-2. Tuition Charge and Receipt**

| Stage | Staff and screen | Application and data |
| --- | --- | --- |
| 1. Charge | Admin opens a student’s enrollment and selects a billing month. | The system validates the enrollment and enforces one monthly charge per student and class. |
| 2. Receive | Admin enters the amount received to date and the receipt date. | Flask validates amount bounds and updates the selected charge in PostgreSQL. |
| 3. Review | Admin reads the charge status and filtered monthly totals. | Balances derive from stored due and received amounts. The receipt date does not change the billing month. |

### 9.2. Enrollment and Cutover Diagrams

**Figure A-3. Group Placement Change**

| Stage | Staff and screen | Application and data |
| --- | --- | --- |
| 1. Select | Admin opens the existing student enrollment. | Flask verifies Admin access and finds the current student/class relationship. |
| 2. Change | Admin chooses the destination group or marks the enrollment withdrawn. | The destination must belong to the same recreational class. Talent classes use class-level placement. |
| 3. Verify | Admin reviews the resulting roster and earlier charges. | Current placement changes the authorized coach scope. Historical tuition remains linked to the student and class. |

**Figure A-4. Excel-to-Web Cutover**

| Stage | Staff and screen | Application and data |
| --- | --- | --- |
| 1. Stage | Admin supplies and freezes the workbook copy. | The project team maps source sheets and columns to validated database records. |
| 2. Review | Admin resolves unknown classes, student matches and ambiguous payments. | The transfer process records rejected rows and accepts only the confirmed records. |
| 3. Approve | Admin compares source and target totals. | The accepted web release becomes the operating record after reconciliation. |

### 9.3. Excel Cutover Checklist

1. Preserve the source

Save a read-only copy of the workbook used for transfer. Identify the owner and record which sheets and billing months are included.

2. Map records

Map student IDs, full names, phones, class names, group labels and monthly tuition columns to target fields. Keep a list of ambiguous names and unmapped class labels.

3. Validate in staging

Check required fields, unique monthly charge keys, valid enrollment references and amount relationships. Distinguish confirmed unpaid entries from blanks and unknown values.

4. Reconcile with the manager

Compare class enrollment counts and monthly sums. Review exceptions row by row. Record source references and accepted decisions before the move.

5. Switch the operational record

After the manager approves reconciliation, staff make later changes in the web system. Retain the workbook as a reference for the imported period.

6. Verify first operations

Sign in with Admin and Coach test accounts, open the expected rosters, record a permitted test change, and compare the resulting tuition summary.

Cutover Record to Retain

Retain the source workbook reference, mapped class and month labels, invalid-row report, counts by class, tuition totals by month, and the manager’s recorded resolution of material differences. This provides a baseline for future reconciliation without requiring staff to maintain the workbook in parallel.
