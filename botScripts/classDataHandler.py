import datetime
import json

from filepaths import SUPPORTEDCLASSES
import mysql.connector
import launcher.settingParser as sP


mydb_pool = mysql.connector.pooling.MySQLConnectionPool(
    pool_name = "garvisDbPool",
    host=sP.ReadSettings().dbhost,
    user=sP.ReadSettings().dbusr,
    passwd=sP.ReadSettings().dbpsw,
    database=sP.ReadSettings().dbname,
)


def set_user_class(user_chat_id: int, user_class: str):
    myConnection = mydb_pool.get_connection()
    myC = myConnection.cursor()
    user_class = user_class.upper()
    if get_user_class(user_chat_id) is None:
        print("INSERTING USER")
        now=datetime.datetime.now().strftime("%Y-%m-%d")
        myC.execute(
            "INSERT INTO `users` VALUES (%s,%s,%s,%s,%s)",
            (user_chat_id,user_class,0,now,0),
        )
    else:
        print("UPDATING USER")
        myC.execute(
            "UPDATE users SET classeUtente=%s WHERE telegramID=%s;",
            (user_class, user_chat_id,),
        )
    myConnection.commit()
    myConnection.close()

def get_user_class(user_chat_id: int) -> str | None:
    myConnection = mydb_pool.get_connection()
    myC = myConnection.cursor()
    myC.execute(
        "SELECT classeUtente FROM users WHERE telegramID = %s",
        (user_chat_id,),
    )
    row = myC.fetchone()
    myConnection.commit()
    myConnection.close()
    return str(row[0]) if row else None

def is_class_supported(user_class: str) -> bool:
    user_class=user_class.upper()
    with open(SUPPORTEDCLASSES) as f:
        supported_classes = json.load(f)
        return user_class in supported_classes

def is_user_admin(user_id: int) -> bool:
    myConnection = mydb_pool.get_connection()
    myC = myConnection.cursor()
    myC.execute(
        "SELECT lvlAdmin FROM users WHERE telegramID = %s",
        (user_id,),
    )
    row = myC.fetchone()
    myConnection.commit()
    myConnection.close()
    return row[0]>=2 if row else False

if __name__ == "__main__":
    raise RuntimeError("This file is only for providing class data handling to other scripts it should never be run")

