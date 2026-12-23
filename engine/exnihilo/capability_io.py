"""Portable capability contract; generated specifications contain no executable Python."""
from .cosmos import execute, bounded
from .laboratory import encode, decode, observe_action


def invoke(capability,request):
    if not isinstance(request,dict):raise ValueError('request object required')
    operation=request.get('operation','inspect');kind=capability['kind']
    if operation=='inspect':return {k:v for k,v in capability.items() if k not in ('library','observations','actions')}
    if kind=='codebook':
        if operation=='encode':return encode(capability,request['symbol'])
        if operation=='decode':return decode(capability,request['observation'])
        if operation=='simulate':
            action=encode(capability,request['symbol'])
            return observe_action(capability['world'],action,capability['observer'],capability['library'],request.get('initial',0))
    elif kind=='cosmos' and operation=='transform':return execute(capability['program'],request['input'],capability['library'])
    elif kind=='byte-map' and operation in ('transform','inverse'):
        values=request['input'];bounded(values)
        if not isinstance(values,list) or any(type(x) is not int or not 0<=x<=255 for x in values):raise ValueError('byte array')
        table=capability['table']
        if operation=='inverse':table=sorted(range(256),key=table.__getitem__)
        return [table[x] for x in values]
    raise ValueError('operation incompatible with capability contract')
