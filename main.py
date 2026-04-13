import boto3
import requests
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
from boto3.dynamodb.conditions import Key

BUCKET_NAME = "dp3-epj7rf"
TABLE_NAME = "cville-weather-tracking"
URL = "https://api.open-meteo.com/v1/forecast?latitude=38.0293&longitude=-78.4767&current_weather=true"

def run_pipeline():
    # this fetches the current weather
    resp = requests.get(URL).json()
    curr_temp = resp['current_weather']['temperature']
    ts = datetime.utcnow().isoformat()

    # here im connecting to the dynamodb table
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table(TABLE_NAME)

    # getting the delta
    response = table.query(
        KeyConditionExpression=Key('location').eq('Charlottesville'),
        ScanIndexForward=False, Limit=1
    )
    
    delta = 0
    if response['Items']:
        prev_temp = float(response['Items'][0]['temperature'])
        delta = curr_temp - prev_temp

    # saving to dynamodb
    table.put_item(Item={
        'location': 'Charlottesville',
        'timestamp': ts,
        'temperature': str(curr_temp),
        'delta': str(delta)
    })

    # generating plot to get all data points points
    all_data = table.query(KeyConditionExpression=Key('location').eq('Charlottesville'))
    df = pd.DataFrame(all_data['Items'])
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['temperature'] = df['temperature'].astype(float)
    df = df.sort_values('timestamp')

    plt.figure(figsize=(10, 5))
    plt.plot(df['timestamp'], df['temperature'], marker='o', color='orange')
    plt.title("Charlottesville Temperature (72-Hour Tracker)")
    plt.grid(True)
    plt.savefig("plot.png")

    # uploading to s3
    s3 = boto3.client('s3')
    s3.upload_file("plot.png", BUCKET_NAME, "plot.png", 
                   ExtraArgs={'ContentType': 'image/png'})
    
    print(f"Logged {curr_temp}°C (Delta: {delta:.2f})")

if __name__ == "__main__":
    run_pipeline()