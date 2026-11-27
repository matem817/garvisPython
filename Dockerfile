FROM python:3.12-slim

LABEL authors="matem817"

WORKDIR /app

COPY requirements.txt ./

RUN pip install -r requirements.txt

COPY . .

CMD [ "python", "./main.py" ]
