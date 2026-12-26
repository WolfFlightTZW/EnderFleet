# Dependency and license review

Direct dependencies are Flask (BSD-3-Clause) and PyYAML (MIT). Flask
also installs transitive dependencies including Werkzeug, Jinja2, MarkupSafe,
itsdangerous, Click and Blinker. Review the resolved versions and their
license metadata for each distribution before release.

Primary sources

- https://github.com/pallets/flask/blob/main/LICENSE.txt
- https://github.com/yaml/pyyaml/blob/main/LICENSE
- https://github.com/saltstack/salt/blob/master/LICENSE

Salt CLI is an optional external installation, not bundled here. Its
packaging and license notices require review for the intended distribution.
The project has no selected license grant in this snapshot. An owner must
select and add a project license before public release. Do not infer a
license for project code from the dependencies.