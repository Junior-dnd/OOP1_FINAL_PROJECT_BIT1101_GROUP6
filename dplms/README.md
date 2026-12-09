# DPLMS: Digital Permit & License Management System

**Object-oriented desktop frontend (Python, PyQt6) with a PostgreSQL backend**

DPLMS lets citizens apply for permits and licenses, pay fees and track decisions, and lets licensing staff review applications, verify documents, issue and manage licenses and read reports. This repository holds the **OOP frontend** (`dplms/`) and the database script it uses (`dplms_backend.sql`).

> Built by [Group6bit] at Limkokwing University of Creative Technology, Sierra Leone, as a Semester 3 project (Sep 2026 to jan 2027).

This README explains how the solution aligns with the **Digital Public Goods (DPG) Standard** and the Sustainable Development Goals (SDGs), and states honestly what is already done and what is still to do.

---

## 1. What is a Digital Public Good?

Digital public goods are open-source software, open data, open AI models, open standards and open content that adhere to privacy and other applicable best practices, do no harm and help attain the SDGs. The DPG Standard checks a solution against nine indicators. The table below is the group's self-assessment.

| # | DPG indicator | Status | How DPLMS aligns |
|---|---|---|---|
| 1 | Relevance to the SDGs | Met | See section 2 |
| 2 | Use of an approved open license | Met | MIT License (`LICENSE` file); see section 3 |
| 3 | Clear ownership | Met | Copyright holder named in the `LICENSE` file and in this README; see section 3 |
| 4 | Platform independence | Met | Open-source stack, no proprietary dependency; see section 4 |
| 5 | Documentation | Met | README, code comments, project reports; see section 5 |
| 6 | Mechanism for extracting data | Met | Standard PostgreSQL tables and views, CSV report export; see section 6 |
| 7 | Adherence to privacy and applicable laws | Partly | Hashed passwords, minimal data, audit trail; privacy notice still to write; see section 7 |
| 8 | Adherence to standards and best practices | Met | Layered OOP design, parameterised SQL, transactions; see section 8 |
| 9 | Do no harm by design | Met | Role checks, workflow rules, written reasons for decisions; see section 9 |

---

## 2. Indicator 1: Relevance to the SDGs

Permit and license processes in many places depend on paper forms, queues and unclear fees. DPLMS moves them into one transparent, auditable system.

| SDG | How DPLMS contributes |
|---|---|
| **SDG 16: Peace, Justice and Strong Institutions** (target 16.6, effective, accountable and transparent institutions) | Every application has a reference number, a status history and a written reason for rejection or a request for information. Every important action is recorded in an append-only audit log. |
| **SDG 8: Decent Work and Economic Growth** (target 8.3, support for enterprises) | Business trading, import/export, fishing and event permits can be applied for and paid online, reducing time and cost for small businesses. |
| **SDG 9: Industry, Innovation and Infrastructure** | A reusable digital service for public offices, built entirely with open-source tools. |
| **SDG 10: Reduced Inequalities** | All 16 districts of Sierra Leone are built in, so applicants anywhere use the same service and the same fee rules. |

---

## 3. Indicator 2: Open license and Indicator 3: Ownership

- **Licence:** the source code and documentation of this project are released under the **MIT License**, an OSI-approved open-source licence. See the [`LICENSE`](LICENSE) file in the repository root.
- **Owner:** [Group name], students of Limkokwing University of Creative Technology, Sierra Leone. The copyright line in `LICENSE` names the owner. [Confirm with the lecturer whether the university also holds rights.]
- **Third-party components keep their own licences:** PyQt6 (GPL v3 or commercial), psycopg2 (LGPL), PostgreSQL and the pgcrypto extension (PostgreSQL Licence). The MIT licence covers only the group's own code.
- **Note on PyQt6:** PyQt6 is not MIT. Sharing this project's source code under MIT is fine, but if you distribute a packaged application that bundles PyQt6, the GPL v3 terms (or a commercial PyQt licence) apply to that package. Switching the interface to PySide6 (LGPL) would remove this restriction.
- **Assets:** confirm that the logo files in `ui/assets/` are the group's own work or are licensed for reuse before publishing. Icons are drawn in code (`ui/icons.py`), so no external icon pack is used.

---

## 4. Indicator 4: Platform independence

- Python, PyQt6 and PostgreSQL are open source and run on **Windows, Linux and macOS**.
- No proprietary service or cloud account is needed. The program talks only to a PostgreSQL server that the organisation controls.
- Database settings are isolated in one file (`db/config.py`), so the system can be moved to another server without changing code.
- The service layer (`db/*_service.py`) is the only code that knows which database objects to call, so the frontend could be replaced (for example by a web interface) without changing the database.

---

## 5. Indicator 5: Documentation

| Document | Purpose |
|---|---|
| `README.md` (this file) | Overview, DPG alignment, setup |
| `dplms_backend.sql` | Fully commented database script, re-runnable |
| Group Report | Design choices, OOP concepts, database integration, screenshots and DPG alignment |
| Back-end Project Report | Schema, physical model, stored procedures, triggers, views, indexes, transactions and SQL scripts |
| Full Code Explanation | File-by-file walk-through of the Python code and the SQL |
| OOP Question and Answer | Study sheet on the OOP concepts applied |

---

## 6. Indicator 6: Mechanism for extracting data

- All data is stored in standard PostgreSQL tables and **views** (`vw_application_details`, `vw_license_details`, `vw_invoice_details` and others), which can be exported in open formats such as CSV or an SQL dump with the standard `pg_dump` and `COPY` tools.
- The **Reports** page exports the per-permit-type report to a **CSV file** from the interface.
- No data is locked into a proprietary format. Uploaded documents are kept as ordinary files in the `uploads/` folder, with only their names and paths stored in the database.

---

## 7. Indicator 7: Privacy and applicable laws

**Done**

- **Data minimisation:** only what a permit needs is stored (name, contact details, national ID, district, optional date of birth and address).
- **Passwords** are never stored in plain text; they are hashed with bcrypt (`pgcrypto`). Accounts lock after 5 failed logins. The seeded administrator and officer must change their password at first login.
- **Access control:** applicants see only their own applications, invoices, licenses and notifications; staff functions check the caller's role in the database.
- **Accountability:** logins, payments, decisions, permit-fee changes and license changes are written to an append-only audit log that cannot be edited or deleted.
- **No injection risk:** all database calls use parameters, never string concatenation.

**Still to do**

- Write a short privacy notice (what is collected, why, how long it is kept, who can see it) and show it at registration.
- Define a data-retention rule and a way to correct or delete a person's data on request.
- Check requirements of Sierra Leone's data-protection and e-government rules with the lecturer or the client organisation.
- Connect with the limited `dplms_app` database role instead of the `postgres` super-user, and take the password from an environment variable rather than `db/config.py`.

---

## 8. Indicator 8: Standards and best practices

The frontend is **object-oriented** and layered. Every window, page and dialog is a class.

| OOP concept | How it is applied |
|---|---|
| **Encapsulation** | `Session` keeps the signed-in user behind `start()`, `clear()` and `is_staff()`; each page keeps its own state; database settings live in one file. |
| **Inheritance** | `Card` is extended by `StatCard` and `LicenseCard`; all pages extend `QWidget`; all dialogs extend `QDialog`. |
| **Polymorphism** | `MainWindow` stores every page, applicant or staff, in one `QStackedWidget` and treats them all as widgets; `navigate()` calls each page's `refresh()`. |
| **Abstraction** | `db/database.py` hides psycopg2; the service modules hide SQL behind names such as `pay_invoice()`. |
| **Composition** | `MainWindow` is built from a sidebar, a top bar and a page stack; the New Application page is built from four step widgets. |
| **Observer (signals)** | `login_successful` and `logout_requested` connect the windows through `AppController` without them knowing each other. |

Other good practice:

- **Three layers:** screens (`ui/`) never write SQL; services (`db/`) call named views, functions and procedures; the database enforces the rules.
- **Transactions:** every user action runs in one transaction, committing on success and rolling back on any error.
- **Integrity in the database:** primary and foreign keys, CHECK and UNIQUE constraints, 16 triggers, 7 stored procedures, 11 views and 29 indexes.
- **Friendly errors:** database messages and constraint names are converted into readable text for the user.
- **Re-runnable set-up:** the SQL script recreates the schema, so testing can be repeated safely.

---

## 9. Indicator 9: Do no harm by design

- **Fair process:** invalid status changes are blocked by a trigger, and an application cannot be approved until its fee is paid.
- **Explainable decisions:** rejecting an application or requesting more information requires a written note that the applicant can read.
- **Protected records:** submitted applications cannot be deleted, only withdrawn; the audit log cannot be altered; the last active administrator cannot be removed.
- **No double charging:** payments are validated and rows are locked, so an invoice cannot be paid twice.
- **Fixed fees:** the fee is copied to the application at submission, so a later fee change does not surprise an applicant.
- **Reducing exclusion risk (future work):** the interface is currently English only and desktop only. Local-language support and a web or mobile version would help people without a computer.

---

## 10. Project structure

```
dplms/
  main.py                  start-up and window switching (AppController)
  requirements.txt
  db/
    config.py              database settings
    database.py            connect, fetch_all, fetch_one, execute, transaction
    session.py             signed-in user
    auth_service.py        login, register, change password
    applicant_service.py   applicant queries
    admin_service.py       staff queries
  ui/
    theme.py               colours and global stylesheet
    components.py          reusable widgets
    icons.py, branding.py  icons and logo
    login_window.py        sign-in window
    main_window.py         sidebar, top bar and page stack
    applicant_pages.py     7 applicant pages
    admin_pages.py         7 staff pages
    dialogs.py             pop-up dialogs
    assets/                logo files
dplms_backend.sql          PostgreSQL schema, logic and reference data
```

---

## 11. How to run

**Requirements:** Python 3.10 or newer, PostgreSQL 12 or newer (with the `pgcrypto` extension, included in standard installs).

1. In pgAdmin, create an empty database, for example `dplms`.
2. Open the Query Tool on that database, paste `dplms_backend.sql` and run it (F5). The script creates the `pgcrypto` extension, the `dplms` schema and everything else.
3. Edit `db/config.py`: set `dbname` to the database you created and put your PostgreSQL password in `password`.
4. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
5. Start the program:
   ```
   python main.py
   ```

**First login:** sign in as `admin` or `officer` using the starting passwords in the header of `dplms_backend.sql` (you must change the password at first login), or choose **Create an account** to register as an applicant.

---


-

## 13. Licence

Released under the [MIT License](LICENSE). Copyright (c) 2026 [Group6bit1101].

---



Supervisor: [MR Amadious], Limkokwing University of Creative Technology, Sierra Leone.