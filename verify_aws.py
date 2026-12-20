import aws_local,server
with aws_local.database(memory=True) as table:
    first=server.request_state(None)
    body=dict(op='arrival',code='BHOJ-001',version=first['version'])
    result=server.request_state(body)
    assert result['history'][-1]==316
    assert table.get_item(Key={'id':'active'})['Item']['rev']==result['version']
    try: server.request_state(body)
    except ValueError: pass
    else: raise AssertionError('Stale check-in accepted')
    print('Verified Boto3 write and consistent read',result['storage'],result['revision'])
