# Troubleshooting

| Symptom | What to check |
| --- | --- |
| Port 5000 in use | Stop the other process or set `PORT` to a free port. Keep the bind on 127.0.0.1. |
| CSRF error | Reload the form so a fresh token is issued. |
| Login loop | Session expired or password was reset. Sign in again. |
| Upload rejected | Use PNG, JPG, JPEG, PDF, or UTF-8 TXT under 8 MB. |
| PDF fails | Confirm ReportLab installed in the same virtualenv. |
| Termux pip errors | `pkg install python` then recreate `.venv`. |
| Restore asks for login | Expected. The restored database may have different users. |
