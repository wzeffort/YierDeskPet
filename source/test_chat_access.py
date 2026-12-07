import tempfile, unittest, os, hashlib
from pathlib import Path
from unittest.mock import patch
import chat_keys as keys
import group_chat as chat
import ark_chat_service as relay

class Access(unittest.TestCase):
    def test_flow(self):
        with patch.object(keys.sys,'frozen',True,create=True), tempfile.TemporaryDirectory() as temp, patch.object(keys,'STORE',Path(temp)), patch.object(chat,'DATA',Path(temp)):
            with patch.object(keys,'build_opener',side_effect=AssertionError):
                self.assertEqual(chat.request_reply('', '一二', [['你','hi']]), ('','key_required'))
            private='pet_'+('f'*64)
            keys.save(private,'package')
            self.assertEqual(keys.read('package'),private)
            with patch.object(keys.sys,'frozen',False):
                self.assertEqual(keys.read('package'),'')
            self.assertFalse(any(private.encode() in p.read_bytes() for p in Path(temp).iterdir()))
            self.assertFalse(relay.chat_auth(b'',hashlib.sha256(private.encode()).hexdigest()))
            self.assertTrue(relay.chat_auth(('Bearer '+private).encode(),hashlib.sha256(private.encode()).hexdigest()))
            self.assertFalse(relay.chat_auth(b'Bearer wrong',''))
            keys.save('test-personal-123456789')
            self.assertFalse(keys.automatic('host'))
            with patch.object(keys,'direct',return_value=('ok','')) as direct:
                self.assertEqual(chat.request_reply('host','一二',[['你','hi']]),('ok',''))
                self.assertEqual(direct.call_args.args[0],'test-personal-123456789')
            keys.save('')
            self.assertTrue(keys.automatic(''))
            self.assertEqual(chat.private_headers('',private)['Authorization'],'Bearer '+private)
            keys.save('','package')
            self.assertFalse(keys.automatic(''))

if __name__=='__main__':unittest.main()
