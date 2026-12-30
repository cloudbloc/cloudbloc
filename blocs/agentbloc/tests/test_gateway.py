import hashlib, os, unittest, secrets
from unittest.mock import patch
secret=secrets.token_hex(32)
os.environ.update(DAV_SECRET='unused',DAV_HOST='example.invalid',DAV_SERVER='example.invalid',
                  DAV_USER='demo',CLIENT_SHA256=hashlib.sha256(secret.encode()).hexdigest(),
                  ADAPTERS='["files"]',ALLOW_WRITE='false')
import gateway
from files import Files,clean

class Tests(unittest.TestCase):
    def test_path(self):
        for path in ['../x','/x','x//y','x/./y','a\\b','a%2fb','a\r']:
            with self.assertRaises(ValueError):clean(path)
        self.assertEqual(clean('photos/한국.jpg'),'photos/한국.jpg')

    def test_auth(self):
        c=gateway.app.test_client()
        msg={'jsonrpc':'2.0','id':1,'method':'tools/list'}
        self.assertEqual(c.post('/mcp',json=msg).status_code,401)
        h={'Authorization':'Bearer '+secret}
        self.assertEqual(c.post('/mcp',json=msg,headers={**h,'Origin':'https://example.invalid'}).status_code,403)
        from sidecar import create_app
        with patch('agentbloc.runtime.registry.exchange',return_value=create_app().test_client().get('/tools').json):
            self.assertEqual(c.get('/ready').status_code,204)
        self.assertEqual(len(c.post('/mcp',json=msg,headers=h).json['result']['tools']),3)
        self.assertEqual(c.get('/mcp').status_code,405)

    def test_guards(self):
        with self.assertRaises(ValueError):Files().run('upload',dict(path='demo',data=''))
        with patch.dict(os.environ,ALLOW_WRITE='true'):
            f=Files()
        with patch.object(f,'metadata',return_value={'etag':'"v1"','folder':False}), patch.object(f,'request') as send:
            for op,params in [('delete',dict(path='demo',confirm='demo',etag='"old"')),
                              ('delete',dict(path='demo',confirm='other',etag='"v1"')),
                              ('move',dict(path='demo',destination='../x',etag='"v1"')),
                              ('mkdir',dict(path=''))]:
                with self.assertRaises(ValueError):f.run(op,params)
            send.assert_not_called()
            f.run('upload',dict(path='demo',data=''))
            self.assertEqual(send.call_args.args[2]['If-None-Match'],'*')
        with patch.object(f,'metadata',return_value={'etag':'"v1"','folder':True}):
            with self.assertRaises(ValueError):f.run('delete',dict(path='demo',confirm='demo',etag='"v1"'))

if __name__=='__main__':unittest.main()
