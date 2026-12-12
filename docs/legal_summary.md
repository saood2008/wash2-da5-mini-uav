# Legal summary – Decree 288/2025/NĐ-CP and Circular 78/2026/TT-BCA

Project: **DA5 Mini UAV** (WASH 2). We are students, not lawyers. Every row below was checked against the Vietnamese text of the two documents (see "Sources" at the end); where we interpret, we say so.

## The two documents

| | Decree 288/2025/NĐ-CP | Circular 78/2026/TT-BCA |
|---|---|---|
| Vietnamese title | Nghị định quy định về quản lý tàu bay không người lái và phương tiện bay khác | Thông tư quy định chi tiết một số điều của Luật Phòng không nhân dân |
| Issued by / date | Government, 05/11/2025 | Ministry of Public Security, 05/06/2026 |
| In force from | 05/11/2025 (Art. 34.1); **Art. 19.1 and 19.3 from 01/07/2026** (Art. 34.2) | 20/07/2026 (Art. 26.1) |
| Replaces | Decree 36/2008/NĐ-CP (Art. 34.3a) | – |
| Covers | Classes, import, research/production, registration conditions, operating conditions, flight permits, pilot licences | Registration procedure, registration number, flight-management device (for all vehicles except Ministry of Defence ones) |

Both are in force today (12/12/2026). The Ministry of National Defence has published a draft decree amending Decree 288 (Government portal notice dated 29/09/2026, comment period closed); check whether it has been issued before any real flight.

## Our two cases

- **Case A – main build:** F450-class quad, take-off mass about 1.07 kg → **Type 2**. Self-assembled. Purpose: scientific research and flight training. Flies a pre-programmed mission (`mission.plan`).
- **Case B – sub-250 g option:** about 200 g → **Type 1** (must stay under 0.25 kg including battery and any tag).

## Summary table

| Document, article | What it says | How it applies to our project |
|---|---|---|
| Decree 288, Art. 4.1 | Classes by take-off weight: Type 1 < 0.25 kg; Type 2 0.25 to < 2 kg; Type 3 2 to < 25 kg; Type 4 25 to < 150 kg; Type 5 ≥ 150 kg | Case A = Type 2. Case B = Type 1 |
| Decree 288, Art. 4.3 | Purposes include: commercial, agriculture, survey, **recreation** (d), **scientific research and technology development** (đ), **flight training** (e), official duty | Our flights are research / training, **not recreation** |
| Decree 288, Art. 18.1–18.2 | Registration needs proof of legal ownership and compliance with technical standards issued or recognised by the Ministry of National Defence | Keep invoices for every part in the BOM |
| Decree 288, Art. 18.3(a) | A **self-assembled vehicle, or one still in research / testing**, needs a technical-condition confirmation from a recognised manufacturer or legal entity, plus ownership proof or the owner's written commitment; it then gets registration or **temporary registration** | Case A is self-assembled → this is our registration route |
| Decree 288, Art. 19.1 (from 01/07/2026) | The vehicle must have a valid registration or temporary registration certificate | No real flight before registration |
| Decree 288, Art. 19.2 | The pilot must be 18 or older (except for vehicles under 0.25 kg) and free of alcohol and drugs | Pilots of Case A must be 18+ |
| Decree 288, Art. 19.3 and Art. 27.1 (from 01/07/2026) | ≥ 0.25 kg: **visual-flight licence (Class A / Hạng A)**. ≥ 2 kg, beyond visual line of sight, or **flying a pre-set program through a central controller**: **instrument-flight licence (Class B / Hạng B)**. Licences are valid 10 years (Art. 27.2) and issued by the Ministry of National Defence | Case A manual flights in sight need Class A. Our reading: flying `mission.plan` automatically is a "pre-set program", so it needs Class B (interpretation – confirm) |
| Decree 288, Art. 21.1(b) | Flight-permit exemption only for **recreational** unmanned aircraft under 0.25 kg outside prohibited / restricted areas (and for emergency rescue) | Neither case is exempt: Case A is too heavy; Case B is under 0.25 kg but used for research, not recreation |
| Decree 288, Art. 21.1(đ) | A temporarily registered vehicle only gets a permit limited to a defined geographic area | Expect a small, fixed test area |
| Decree 288, Art. 21.2, 21.4 | Ministry of National Defence issues permits; one permit per activity, at most 30 days | One permit per test campaign |
| Decree 288, Art. 22.2 | Apply at least **7 days** before the flight (12 days if a NOTAM is needed); answer within 5 working days | Plan field tests more than a week ahead |
| Decree 288, Art. 23 | The permit states operator, pilot, vehicle and registration number, **flight area (WGS-84 polygon or centre + radius), height**, purpose, time | Our geofence (`GF_MAX_HOR_DIST`, `GF_MAX_VER_DIST`) must sit inside the permitted area |
| Decree 288, Art. 25.1–25.3 | Carry the permit, registration and licence; coordinate at least 24 h before; for flights **50 m or higher** a flight forecast goes to the regional flight-management centre at least 24 h ahead | We cap height at 50 m in the geofence and keep papers on site |
| Circular 78, Art. 1, 4 | Registration of all unmanned aircraft (except Ministry of Defence) in a system run by the Ministry of Public Security | Case A must be registered there |
| Circular 78, Art. 5 | Registration number = vehicle ID, format `AB-X-N1N2N3N4-CD` (province code, C/K = with/without engine, serial, TN/NN = Vietnamese/foreign owner) | Mark the number on the airframe |
| Circular 78, Art. 6 | **Flight-management device**: an electronic tag or device holding the registration number, fitted by the registering agency at registration | Add its mass to the mass budget (Case B: it may push the vehicle over 250 g – mass UNVERIFIED) |
| Circular 78, Art. 7, 9 | Conditions refer back to Decree 288 Art. 18.1–18.3; the dossier includes the declaration form (Form 01), owner papers, ownership proof, technical-standard proof | Prepare these with the lab |
| Circular 78, Art. 8 | Provincial police register vehicles of Vietnamese organisations and individuals; the Ministry's Department of Cyber Security and High-Tech Crime Prevention registers temporary-registration cases | Hà Nội police, or that department if temporary |
| Circular 78, Art. 14 | Temporary registration (e.g. testing) is valid up to 60 days, extendable once by up to 30 days | Fits a short test campaign |

## Conclusion – which case are we?

**The project falls under Case A: a self-assembled Type 2 unmanned aircraft (0.25 kg to under 2 kg) used for scientific research / flight training, flying a pre-programmed mission.**

For any real flight this means, in order:
1. Technical-condition confirmation and registration or temporary registration, with the flight-management device fitted (Decree 288 Art. 18.3a, 19.1; Circular 78 Art. 6, 9, 14).
2. A pilot aged 18+ holding a Class A licence for manual flights in sight, or Class B for automatic missions (Decree 288 Art. 19.2, 19.3, 27.1).
3. A flight permit from the Ministry of National Defence, applied for at least 7 days ahead (Art. 21, 22), with our geofence inside the permitted area (Art. 23).
4. Papers on site, coordination 24 h before, height under 50 m (Art. 25).

Case B (under 250 g) removes the licence and the age limit, but **not** the permit, because the exemption is for recreation only.

**This assignment is simulation only (PX4 SITL). No aircraft leaves the ground, so no registration, licence or permit is used.** That is our reading; the decree regulates flights of real vehicles. Confirm with the lab before Stage 3 (first hover) in `SAFETY.md`.

## How it works (5 lines)
1. Weigh the vehicle → the weight gives the Type (Art. 4.1).
2. The Type and the way we fly give the licence class (Art. 19.3, 27.1).
3. The purpose (research, not recreation) decides that we need a permit (Art. 21.1b).
4. Registration and the tag come from the police system (Circular 78).
5. The permit's area and height become our geofence numbers.

## Sources (all opened on 12/12/2026)
- Decree 288/2025/NĐ-CP, Vietnamese text, National Legal Database: https://vbpl.vn/TW/Lists/vbpq/Attachments/183413/288.2025.ND-CP.doc (opened; number, date and Art. 34 match).
- Decree 288/2025/NĐ-CP, English text: https://english.luatvietnam.vn/decree-no-288-2025-nd-cp-dated-november-5-2025-of-the-government-providing-the-management-of-unmanned-aircraft-and-other-aerial-vehicles-418028-doc1.html (opened; Art. 4.1, 19.3, 21.1b match).
- Full Vietnamese text of both documents, read article by article from the open dataset `th1nhng0/vietnamese-legal-documents` (a copy of vbpl.vn, CC BY 4.0): https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents – record 183413 (Decree 288) and record "78/2026/TT-BCA".
- Circular 78/2026/TT-BCA, news summary: https://luatvietnam.vn/tin-van-ban-moi/tu-20-7-2026-drone-duoc-cap-ma-dinh-danh-va-quan-ly-tren-he-thong-dien-tu-186-109671-article.html (opened; Art. 5, 6, 11.3 and the 20/07/2026 date match).
- Draft amendment notice (Government portal): https://chinhphu.vn/du-thao-vbqppl/du-thao-nghi-dinh-sua-doi-bo-sung-mot-so-dieu-nghi-dinh-so-288-2025-nd-cp-quy-dinh-quan-ly-tau-b-7934 (opened; the page does not list which articles change).
- UNVERIFIED: the official web page of Circular 78 on the Ministry of Public Security site was not opened; the mass of the flight-management device is not stated in the circular.
