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

    def chek_session(self):
        r=self.session.get(CVVURL + "/rest/w1/xauth/myportfolio")
        if r.status_code == 401:
            self.start_session()

    def get_bacheca(self):
        self.chek_session()
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard")
        return r.json()

    def get_attachment(self, pubId, attachNum):
        self.chek_session()
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard/attach/CF/{pubId}/{attachNum}")
        print(r.status_code)
        return r.content
