"""Run the combined app with AWS DynamoDB Local and the AWS SDK for Python."""
import hashlib, os, socket, subprocess, time, urllib.request, zipfile, sys, webbrowser
from pathlib import Path
from contextlib import contextmanager
import server

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'.runtime'
URL='https://s3.ap-south-1.amazonaws.com/dynamodb-local-mumbai/dynamodb_local_latest.zip'
DIGEST='a3cb28740ea3875a7b0e14cfb13ced686f36ce27bc00f13f8a7d72ddeee6c9b1'

def runtime():
    folder=CACHE/'ddb'
    if not (folder/'DynamoDBLocal.jar').exists():
        CACHE.mkdir(exist_ok=True)
        archive=CACHE/'ddb.zip'
        print('Fetching AWS DynamoDB Local...')
        urllib.request.urlretrieve(URL,archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=DIGEST:
            raise RuntimeError('AWS archive changed. Verify the new release before updating DIGEST.')
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
    return folder

@contextmanager
def database(memory=False):
    import boto3
    from botocore.config import Config
    folder=runtime()
    print('Starting DynamoDB Local. The first start may take a minute.',flush=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    args=['java','-Djava.net.preferIPv4Stack=true','-Djava.library.path=./DynamoDBLocal_lib','-jar','DynamoDBLocal.jar','-disableTelemetry','-sharedDb','-port',str(port)]
    if memory: args.append('-inMemory')
    process=subprocess.Popen(args,cwd=folder)
    try:
        for _ in range(120):
            if process.poll() is not None: raise RuntimeError('Java stopped unexpectedly.')
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.25): break
            except OSError: time.sleep(.25)
        else: raise RuntimeError('DynamoDB Local startup timeout')
        db=boto3.resource('dynamodb',region_name='ap-south-1',endpoint_url=f'http://127.0.0.1:{port}',
            aws_access_key_id='local',aws_secret_access_key='local',config=Config(proxies={},connect_timeout=4,read_timeout=60,retries={'max_attempts':1}))
        table=db.Table('BhojEvents')
        try: table.load()
        except db.meta.client.exceptions.ResourceNotFoundException:
            db.create_table(TableName=table.name,KeySchema=[dict(AttributeName='id',KeyType='HASH')],
                AttributeDefinitions=[dict(AttributeName='id',AttributeType='S')],
                ProvisionedThroughput=dict(ReadCapacityUnits=1,WriteCapacityUnits=1))
            table.wait_until_exists()
        server.demo_table=table
        yield table
    finally:
        server.demo_table=None
        process.terminate()
        process.wait(timeout=10)

if __name__=='__main__':
    with database(), server.ThreadingHTTPServer(('127.0.0.1',0),server.Web) as http:
        url=f'http://127.0.0.1:{http.server_port}/'
        print('AWS SDK + DynamoDB Local |',url,flush=True)
        if '--open' in sys.argv: webbrowser.open(url)
        try: http.serve_forever()
        except KeyboardInterrupt: pass

