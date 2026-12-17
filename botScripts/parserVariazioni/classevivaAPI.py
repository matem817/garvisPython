import requests
from botScripts.parserVariazioni import headers

CVVURL="https://web.spaggiari.eu"

class Session:
    def __init__(self, usr: str, psw: str) -> None:
        self.cred=(usr,psw)
        self.session = requests.Session()
        self.session.headers=headers.req_heders
        self.userid=None
        self.start_session()
        #print(response_json)
        #print(self.userid)

    def start_session(self) -> None:
        auth = self.session.post(CVVURL + "/auth-p7/app/default/AuthApi4.php", data={
            "a": "aLoginPwd",
            "cid": "",
            "uid": self.cred[0],
            "pwd": self.cred[1],
            "pin": "",
            "target": ""
        })
        response_json = auth.json()
        self.userid = response_json["data"]["auth"]["accountInfo"]["id"]

    def get_bacheca(self):
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard")
        return r.json()

    def read_circolare(self, pubId):
        r=self.session.post(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard/read/CF/{pubId}/101")

    def get_attachment(self, pubId, attachNum):
        self.read_circolare(pubId)
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard/attach/CF/{pubId}/{attachNum}")
        print(r.status_code)
        return r.content
