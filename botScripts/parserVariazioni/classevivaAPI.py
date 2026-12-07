import requests
from botScripts.parserVariazioni import headers

CVVURL="https://web.spaggiari.eu"

class Session:
    def __init__(self, usr: str, psw: str) -> None:
        self.session = requests.Session()
        self.session.headers=headers.req_heders
        auth=self.session.post(CVVURL+"/auth-p7/app/default/AuthApi4.php", data={
            "a": "aLoginPwd",
            "cid":"",
            "uid":usr,
            "pwd":psw,
            "pin":"",
            "target":""
        })
        response_json=auth.json()
        self.userid=response_json["data"]["auth"]["accountInfo"]["id"]
        #print(response_json)
        #print(self.userid)

    def get_bacheca(self):
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard")
        return r.json()

    def get_attachment(self, pubId, attachNum):
        r=self.session.get(CVVURL + f"/rest/w1/students/{self.userid}/noticeboard/attach/CF/{pubId}/{attachNum}")
        print(r.status_code)
        return r.content