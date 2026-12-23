"""Test adapter only; replace with your trusted coding-agent integration."""
import json,sys
context=json.load(sys.stdin)
a,b=context['fields'][:2]
print(json.dumps({'policy':['add',a,['mul',.2,b]],'probe':['sub',a,b]}))
