import unittest
from unittest.mock import patch
import console

class ConsoleTests(unittest.TestCase):
    @patch.object(console,'discover',return_value={'targets':[{'id':'node-a','transport':'salt-minion'}],'duplicates':[]})
    @patch.object(console.subprocess,'run')
    def test_exact_readonly(self,run,discover):
        run.return_value.returncode=0
        run.return_value.stdout='{}'
        run.return_value.stderr=''
        result=console.invoke('config',['node-a'],'salt-minion','test.ping',[])
        self.assertEqual(result['returncode'],0)
        self.assertEqual(run.call_args.args[0][-3:],['-L','node-a','test.ping'])
        with self.assertRaises(ValueError):console.invoke('config',['node-a'],'salt-minion','cmd.run',['id'])
        with self.assertRaises(ValueError):console.invoke('config',['*'],'salt-minion','test.ping',[])
