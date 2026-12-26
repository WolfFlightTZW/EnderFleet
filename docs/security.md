# Security

Use only on a trusted local machine. The development server binds to
127.0.0.1. Authentication stores a salted password hash and session key
outside the repository. Protect that directory with operating-system
permissions. The application checks the request host and requires an origin
and CSRF token for the ping operation. Never expose it through a public
reverse proxy.

Keep private keys, credentials, real pillar data, backups and operational
logs outside Git. Configure trusted host keys independently. Review Salt
permissions before connecting a real environment. This alpha has no
production security certification or multi-user authorization model.
