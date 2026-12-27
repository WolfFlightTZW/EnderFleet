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

## Trust boundaries

The first visitor can create the administrator on an uninitialized instance.
Initialize it locally before granting other users access to the machine. This
alpha has one administrator and no production RBAC or login rate limiting.
The process-wide CSRF token and same-origin checks protect POST controls;
role approvals additionally expire after three minutes and are consumed once,
bound to the authenticated session, exact target and registered SLS name.
The token does not freeze state files or pillar. Review changes to those
sources and preview again if they change before applying.

Salt executes with the controller's existing authority. A registered SLS can
change its target substantially. Only trusted operators should control the
registry, Salt configuration, state roots and pillar. Salt results can contain
sensitive data. Do not share raw output or expose the development server.
Use pinned SSH host keys and protect the controller and its Salt PKI. Keep
recovery access and backups independently. A compromised controller or local
administrator is outside this alpha's protection boundary.