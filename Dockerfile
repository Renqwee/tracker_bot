FROM python:3.14-slim

WORKDIR /tracker

COPY ./requirements.txt .

RUN pip install -r requirements.txt

COPY . /tracker

CMD ["python", "main.py"]