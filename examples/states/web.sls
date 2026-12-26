# Synthetic example. This is never applied by the alpha web interface.
# Explicitly opt in to package/service convergence in a separate Salt run.
{% if pillar.get('example_web', {}).get('manage', false) %}
example-web-package:
  pkg.installed:
    - name: {{ pillar['example_web']['package'] | yaml_dquote }}
example-web-service:
  service.running:
    - name: {{ pillar['example_web']['service'] | yaml_dquote }}
    - enable: true
    - require:
      - pkg: example-web-package
{% else %}
example-web-review:
  test.nop:
    - name: Example management is disabled
{% endif %}