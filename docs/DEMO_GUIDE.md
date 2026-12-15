# MOVEWISE Demo Guide

All demo accounts and preloaded records are **clearly labelled synthetic demo data** intended strictly for functional evaluation—never real clinical predictions.

## Demo Accounts
Password for all demo accounts: `MovewiseDemo!2026`

| Role | Email | Capabilities |
| :--- | :--- | :--- |
| Sports User | `athlete.demo@movewise-demo.org` | Squat/Lunge/Push-up camera studio, history, analytics, physio sharing, Sports AI Assistant |
| Sports Physiotherapist | `physio.demo@movewise-demo.org` | Review explicitly shared sports sessions, write professional notes and feedback |
| Parent | `parent.demo@movewise-demo.org` | Infant profile (synthetic preterm baby Aarav), milestones, growth chart, infant camera, consents, screening report |
| Infant Clinician | `clinician.demo@movewise-demo.org` | Authorized infant list, clinical notes, referrals, follow-ups |
| Administrator | `admin.demo@movewise-demo.org` | Full oversight, user directory, security audit logs, demo reset |

## Resetting Demo Data
Click **Reset Synthetic Demo Data** on the Unified Dashboard (when signed in as a demo account or admin), or call `POST /demo/reset`.
