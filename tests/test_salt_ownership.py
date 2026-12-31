import unittest
from salt_ownership import annotate


class OwnershipTests(unittest.TestCase):
    def test_shebang_encoding_and_repeat(self):
        source='#!/usr/bin/python3\n# coding: utf-8\nprint(1)\n'
        out,meta=annotate(source,'roles/example.sls','python')
        self.assertTrue(out.startswith('#!/usr/bin/python3\n# coding: utf-8\n# Managed by Salt'))
        self.assertEqual(annotate(out,'roles/example.sls','python')[0],out)
        self.assertEqual(meta['scope'],'file')

    def test_section_and_immutable(self):
        out,meta=annotate('enabled = true\n','roles/config.sls','ini',section=True)
        self.assertTrue(out.startswith('; Managed by Salt'))
        self.assertEqual(meta['scope'],'section')
        data,meta=annotate('signed bytes','roles/artifact.sls','binary',immutable=True)
        self.assertEqual(data,'signed bytes')
        self.assertEqual(meta['owner'],'Salt')

    def test_invalid_source(self):
        with self.assertRaises(ValueError):annotate('x','bad\nsource','yaml')
