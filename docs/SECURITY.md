# Security Posture

- Per-session CSRF tokens enforced across state-changing requests when `WTF_CSRF_ENABLED=True`.
- Hardened HTTP response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Cross-Origin-Opener-Policy: same-origin`, `Referrer-Policy`).
