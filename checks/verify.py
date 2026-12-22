"""Offline fixture verification. No credentials, model calls or provider requests."""
import copy, json, re
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from jsonschema import Draft202012Validator as Validator, FormatChecker
from jsonschema.exceptions import ValidationError

base=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((base/path).read_text(encoding='utf-8'))
def example(n):
    return read(next((base/'examples').glob(f'{n:02d}-*.json')))
def require(value, label):
    if not value: raise ValueError(label)
def schema(name):
    s=read('contracts/'+name+'.schema.json')
    Validator.check_schema(s)
    return Validator(s,format_checker=FormatChecker())
def paths(definition, path=''):
    output=[]
    for key, shape in definition.get('properties',{}).items():
        p=f'{path}/{key}'
        output.append(p)
        if shape.get('type')=='array':
            output+=paths(shape['items'],p+'/*')
        else:
            output+=paths(shape,p)
    return output
def expected_failure(label,fn):
    try:fn()
    except (ValueError,ValidationError): return
    raise AssertionError('Invalid case passed: '+label)

card=schema('lead-card')
delta=schema('interaction-delta')
orig=read('contracts/legacy-paths.json')
require(len(orig)==70 and orig==paths(card.schema),'70 legacy paths')
fields=delta.schema['properties']['changes']['items']['properties']['fieldId']['enum']
require(len(set(fields))==22,'core definitions')
plan=(base/'DEX_android_implementation_plan.md').read_text(encoding='utf-8')
require(all('`'+n+'`' in plan or '`'+n+'[]`' in plan for n in fields),'field coverage')
record=example(1)
all_events=record['events']
byid={e['id']:e for e in all_events}
def validate_delta(d):
    delta.validate(d)
    limit=byid[d['interactionId']]['occurredAt']
    evidence={}
    for e in all_events:
        if e['occurredAt']<=limit:
            for turn in e.get('turns',[e]):
                if 'text' in turn:evidence[turn['id']]=turn['text']
    for item in d['changes']+d['promises']+d['recommendations']+d['chronology']+[d['meeting']]:
        for ev in item['evidence']:
            require(ev['sourceId'] in evidence and ev['quote'].strip() and ev['quote'] in evidence[ev['sourceId']], 'unmatched or future quote')
    if d['meeting']['status']!='none':
        require(d['meeting']['evidence'],'missing meeting evidence')
for x in (2,3):validate_delta(example(x))
def validate_report(report):
    card.validate(report)
    sch=report['follow_up_scheduling']
    require(sch['value3']==report['custom_action_plan']['follow_up_date'],'conflicting schedule')
    require(sch['occuredat']==byid['C2']['occurredAt'],'wrong original time')
    metrics=report['salesperson_performance_metrics']
    require(all(v is None for v in metrics['speaking_time_distribution'].values()),'excerpts have no durations')
    require(report['prospect_details']['financial_capability_level'] is None,'inferred buyer wealth')
for n in (4,5):validate_report(example(n))
pre,post,invite,metals,expect=[example(n) for n in range(4,9)]
def validate_invite(event):
    require(set(event)=={'subject','attendees','startUtc','endUtc','agenda'},'internal properties in invite')
    require(event['attendees']==[record['contact']['email']],'unauthorized recipient')
    require(not re.search('psycholog|hot_buttons|objection|score|coaching|value1|value2|setup price|\\$1,800',json.dumps(event),re.I),'internal content in invitation')
    a=datetime(2027,1,14,10,0,tzinfo=ZoneInfo(record['timezone'])).astimezone(timezone.utc)
    def stamp(dt):return dt.isoformat().replace('+00:00','Z')
    require(stamp(a)==event['startUtc']==post['follow_up_scheduling']['value3'],'meeting zone')
    require(stamp(a+timedelta(minutes=15))==event['endUtc'],'meeting length')
validate_invite(invite)
require(pre['custom_action_plan']['follow_up_date'] is None and example(3)['meeting']['status']=='tentative','invented Thursday slot')
require(expect['C2']['score']==pre['psychological_analysis']['prospect_score']==sum([40,20,20,20,40]),'C2 score')
require(expect['E2']['score']==post['psychological_analysis']['prospect_score']==sum([40,20,20,40,40]),'E2 score')
require(not expect['E1']['receiptConfirmed'] and expect['E1']['quoteSent'],'provider status')
require(not expect['C1']['smsAllowed'] and not expect['C2']['smsAllowed'] and byid['H1']['owner']==expect['C2']['owner'],'owner or permission')
require(not expect['E2']['testPlanFulfilled'] and expect['E2']['routingTest']=='open','booking closed the proof requirement')
def validate_finance(item):
    f=item['expected']
    require(f['reportedHoldingsUSD']==150000 and f['possibleAllocationUSD']==20000 and f['authorizedOrderUSD'] is None and f['availableCashUSD'] is None,'financial overreach')
validate_finance(metals)
blocks=[json.loads(x) for x in re.findall(r'```json\n(.*?)\n```',plan,re.S)]
for block in blocks:
    if 'chronology' in block: validate_delta(block)
    if 'prospect_details' in block:card.validate(block)
require(len(blocks)==4,'embedded JSON samples')
bad=copy.deepcopy(pre)
del bad['follow_up_scheduling']['occuredat']
expected_failure('dropped key',lambda:validate_report(bad))
bad=copy.deepcopy(pre)
bad['psychological_analysis']['prospect_score']=201
expected_failure('invalid score',lambda:validate_report(bad))
bad=copy.deepcopy(pre)
bad['custom_action_plan']['follow_up_date']=invite['startUtc']
expected_failure('conflicting times',lambda:validate_report(bad))
bad=example(3)
bad['changes'][0]['evidence'][0]['quote']='I have signed.'
expected_failure('false quote',lambda:validate_delta(bad))
bad=example(3)
bad['changes'][0]['evidence']=[{'sourceId':'E2','quote':byid['E2']['text']}]
expected_failure('future evidence',lambda:validate_delta(bad))
bad=example(3)
del bad['recommendations'][0]['why']
expected_failure('missing reason',lambda:validate_delta(bad))
bad=example(3)
bad['recommendations'][0]['example']=''
expected_failure('no example',lambda:validate_delta(bad))
bad=example(6)
bad['attendees'].append('sam@example.com')
expected_failure('extra recipient',lambda:validate_invite(bad))
bad=example(6)
bad['value1']='private'
expected_failure('lead card leak',lambda:validate_invite(bad))
bad=example(7)
bad['expected']['authorizedOrderUSD']=150000
expected_failure('holdings became purchase',lambda:validate_finance(bad))
print('PASS: 70 original key paths, 22 core fields, 8 synthetic fixtures, 4 embedded JSON samples and 10 negative checks.')
print('These tests exercise the specification examples only. No Android, model, backend or provider was executed.')

