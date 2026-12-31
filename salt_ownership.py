"""Format-aware ownership annotation for newly generated Salt-managed text."""
import re


def annotate(text, source, format_name, *, section=False, immutable=False):
    """Return content and manifest metadata. Never rewrite immutable artifacts."""
    if not isinstance(text, str) or not isinstance(source, str) or not re.fullmatch(
            r'[A-Za-z0-9_./:-]{1,160}', source):
        raise ValueError('A safe Salt state or template reference is required')
    metadata = dict(owner='Salt', source=source, scope='section' if section else 'file')
    if immutable or format_name not in ('shell', 'python', 'yaml', 'toml', 'ini', 'nginx', 'nft', 'systemd'):
        return text, metadata
    marker = ('Managed by Salt from ' + source)
    prefix = '; ' if format_name == 'ini' else '# '
    line = prefix + marker + (' (managed section)' if section else '')
    if line in text.splitlines():
        return text, metadata
    lines = text.splitlines(keepends=True)
    pos = 1 if lines and lines[0].startswith('#!') else 0
    if format_name == 'python' and pos < len(lines) and re.match(r'^\s*#.*coding[:=]', lines[pos]):
        pos += 1
    if section:
        # The caller supplies only the managed section, never the whole file.
        pos = 0
    lines.insert(pos, line + '\n')
    return ''.join(lines), metadata
