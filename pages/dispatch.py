def dispatch(path, payload):
    parts = path.split('?')[0].split('/')
    body = json.loads(payload)
    user = SimpleNamespace(state=SimpleNamespace(uid=100))
    try:
        if parts[0]=='state':
            result=state(user)
        elif parts[0]=='weights':
            result=weights()
        elif parts[0]=='publish':
            result=publish(int(parts[1]),user)
        elif parts[0]=='unlock':
            result=unlock(parts[1],user,body)
        elif parts[0]=='report':
            result=report(parts[1],user)
        elif parts[0]=='tasks':
            if parts[2]=='submit':
                body['predictions']=[Answer(item) for item in body['predictions']]
            result=operate(parts[1],parts[2],SimpleNamespace(**body),user)
        elif parts[0]=='awards':
            result=awards(parts[1])
        elif parts[0]=='check':
            result=compare(body)
        elif parts[0]=='evidence-test':
            result=run_cases()
        else:
            raise HTTPException(404,'请使用本机完整版')
        return json.dumps(result)
    except HTTPException as error:
        return json.dumps(dict(detail=error.args[1]))
