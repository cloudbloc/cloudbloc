import json,os,unittest
from unittest.mock import patch
from planner_adapter import Planner

@patch.dict(os.environ,PLANNER_HOST="example.invalid",TB_CLIENT_ID="test",TB_CLIENT_SECRET="test",TB_TOKEN="test",PLANNER_WRITE="false")
class Tests(unittest.TestCase):
    def test_read_scope(self):
        p=Planner()
        self.assertEqual(set(p.tools),{"trip_list","trip_history"})
        for name,args in [("trip_add",{}),("trip_list",{"action":"edit"}),("list",{})]:
            with self.assertRaises(ValueError):p.run(name,args)

    @patch("planner_adapter.http.client.HTTPSConnection")
    def test_protocol(self,https):
        os.environ["PLANNER_WRITE"]="true"
        p=Planner()
        conn=https.return_value
        r=conn.getresponse.return_value
        r.status=200
        r.getheader.return_value="application/json"
        r.read.return_value=b'{"ok":true}'
        args=dict(item={"title":"Example"},v=1,id="demo",request_id="1"*32)
        self.assertTrue(p.run("trip_edit",args)["ok"])
        a=conn.request.call_args.args
        self.assertEqual(a[:2],("POST","/planner"))
        self.assertEqual(json.loads(a[2]),dict(action="edit",**args))
        for status in (302,401,409):
            r.status=status
            with self.assertRaises(ValueError):p.run("trip_list",{})
        with self.assertRaises(ValueError):p.run("trip_undo",dict(change="demo",request_id="invalid"))
