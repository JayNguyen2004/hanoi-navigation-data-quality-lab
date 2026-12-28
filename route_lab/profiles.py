"""Explicit research profiles and a conservative subset of OSM conditional syntax.
Fixed local scenario time, not time-dependent arrival clocks. No jurisdictional-law inference.
"""
from datetime import datetime,timedelta
import re

MODES=('motorcar','motorcycle','foot')
ALLOW={'yes','permissive','designated','official'}
DENY={'no','private','destination','customers','delivery','agricultural','forestry','permit','discouraged'}
DAYS=['Mo','Tu','We','Th','Fr','Sa','Su']
MOTOR_CLASSES=set('motorway motorway_link trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service track road'.split())
FOOT_CLASSES=(MOTOR_CLASSES-{'motorway','motorway_link'})|set('footway pedestrian steps path cycleway corridor bridleway'.split())
NONROADS={'construction','proposed','raceway','platform','escape','busway','services','rest_area','turning_circle','turning_loop'}
CLASS_DEFAULT={'motorcar':MOTOR_CLASSES,'motorcycle':MOTOR_CLASSES,'foot':FOOT_CLASSES}
HARD_BARRIER={'block','bollard','jersey_barrier','cycle_barrier','stile','turnstile','kissing_gate','wall','fence'}
UNCERTAIN_BARRIER={'gate','lift_gate','swing_gate','chain','yes','height_restrictor'}
SMART_DAYS='|'.join(DAYS)
DAY_RE=re.compile(r'^(?:(?:'+SMART_DAYS+r')(?:-(?:'+SMART_DAYS+r'))?)(?:,(?:'+SMART_DAYS+r')(?:-(?:'+SMART_DAYS+r'))?)*$')
TIME_RE=re.compile(r'^(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})$')

def parse_time(value):
    d=datetime.fromisoformat(value)
    if d.tzinfo is None or d.utcoffset()!=timedelta(hours=7):
        raise ValueError('Use an ISO timestamp with explicit +07:00 (Hanoi scenario time)')
    return d

def split_top(text):
    """Split semicolon clauses outside parentheses; reject unbalanced conditions."""
    parts=[];depth=0;start=0
    for i,c in enumerate(text):
        if c=='(':depth+=1
        elif c==')':
            depth-=1
            if depth<0:raise ValueError('unbalanced conditional')
        elif c==';' and depth==0:parts.append(text[start:i].strip());start=i+1
    if depth:raise ValueError('unbalanced conditional')
    parts.append(text[start:].strip())
    return parts

def dayset(s):
    if not DAY_RE.fullmatch(s): raise ValueError('unsupported weekday expression '+s)
    out=set()
    for token in s.split(','):
        a,*rest=token.split('-');i=DAYS.index(a)
        if not rest:out.add(i);continue
        j=DAYS.index(rest[0])
        out.update((i+k)%7 for k in range((j-i)%7+1))
    return out

def condition_matches(expr,when):
    expr=expr.strip()
    if expr.startswith('(') and expr.endswith(')'):expr=expr[1:-1].strip()
    minute=when.hour*60+when.minute;answers=[]
    for part in expr.split(';'):
        part=part.strip()
        if not part:raise ValueError('empty condition')
        bits=part.split()
        if len(bits)==2:days=dayset(bits[0]);times=bits[1]
        elif len(bits)==1 and DAY_RE.fullmatch(bits[0]):answers.append(when.weekday() in dayset(bits[0]));continue
        elif len(bits)==1:days=set(range(7));times=bits[0]
        else:raise ValueError('unsupported condition '+expr)
        for token in times.split(','):
            m=TIME_RE.fullmatch(token)
            if not m:raise ValueError('unsupported time interval '+token)
            h1,m1,h2,m2=map(int,m.groups())
            if h1>=24 or m1>=60 or h2>24 or m2>=60 or (h2==24 and m2):raise ValueError('invalid clock interval')
            a,b=60*h1+m1,60*h2+m2
            if a==b:raise ValueError('ambiguous equal-time interval')
            active=(when.weekday() in days and a<=minute<b) if a<b else ((when.weekday() in days and minute>=a) or ((when.weekday()-1)%7 in days and minute<b))
            answers.append(active)
    return any(answers)

def conditional_value(text,when):
    """Last matching clause; validate all clauses even if earlier one matches."""
    out=None
    for clause in split_top(text):
        if clause.count('@')!=1:raise ValueError('expected value @ condition')
        v,e=map(str.strip,clause.split('@'))
        if not v or not e:raise ValueError('empty conditional value')
        if condition_matches(e,when):out=v
    return out

def effective(tags,keys,when):
    """Most-specific static/active conditional tag wins; more general fallback."""
    for key in keys:
        con=tags.get(key+':conditional')
        if con:
            val=conditional_value(con,when)
            if val is not None:return val,key+':conditional'
        if key in tags:return str(tags[key]),key
    return None,None

def access_keys(mode):
    return (mode,'motor_vehicle','vehicle','access') if mode!='foot' else ('foot','access')

def access_allowed(tags,mode,when):
    v,_=effective(tags,access_keys(mode),when)
    return v is None or v in ALLOW

def allowed_way(tags,mode,when):
    h=tags.get('highway')
    if tags.get('area')=='yes' or h in NONROADS:return False,'non_routable_class'
    try:
        v,k=effective(tags,access_keys(mode),when)
        if v is not None and v not in ALLOW:return False,'access_denied_or_unknown'
        # Explicit mode-specific permission can allow exceptional facilities, except non-routable classes.
        if h not in CLASS_DEFAULT[mode] and not (k and k.split(':')[0]==mode and v in ALLOW):return False,'class_default'
        return True,'eligible'
    except ValueError:return False,'unsupported_access_condition'

def direction_for(tags,mode,when):
    keys=('oneway:foot',) if mode=='foot' else ('oneway:'+mode,'oneway:motor_vehicle','oneway:vehicle','oneway')
    val,_=effective(tags,keys,when)
    if val in ('yes','1','true'):return 1
    if val=='-1':return -1
    if val in ('no','0','false'):return 0
    if val is not None:raise ValueError('unsupported oneway value')
    if mode!='foot' and (tags.get('junction')=='roundabout' or tags.get('highway')=='motorway'):return 1
    return 0

def allowed_direction(tags,mode,when,forward):
    suffix='forward' if forward else 'backward'
    specific=tuple(k+':'+suffix for k in access_keys(mode))
    value,_=effective(tags,specific,when)
    return value is None or value in ALLOW

def barrier_allowed(tags,mode,when):
    # Only explicit mode/access permission overrides barrier defaults.
    try:v,k=effective(tags,access_keys(mode),when)
    except ValueError:return False
    if v is not None:return v in ALLOW
    b=tags.get('barrier')
    if b in UNCERTAIN_BARRIER:return False
    if mode!='foot' and b in HARD_BARRIER:return False
    if mode=='foot' and b in {'wall','fence','block','jersey_barrier'}:return False
    return True

def restriction_value(tags,mode,when):
    """Return (state, value). Generic restrictions apply to vehicles, not foot."""
    rtype=tags.get('type','restriction')
    mode_keys=('restriction:'+mode,'restriction:motor_vehicle','restriction:vehicle') if mode!='foot' else ('restriction:foot',)
    try:
        specific,key=effective(tags,mode_keys,when)
        if specific is not None:return 'active',specific
        # A mode-specific conditional can be inactive: generic may still apply.
        if mode=='foot':return 'not_applicable',None
        if rtype!='restriction' and rtype!='restriction:'+mode and rtype not in ('restriction:motor_vehicle','restriction:vehicle'):
            return 'not_applicable',None
        exceptions={s.strip() for s in tags.get('except','').split(';')}
        if exceptions.intersection({mode,'motor_vehicle','vehicle'}):return 'excepted',None
        v,key=effective(tags,('restriction',),when)
        if v is None:
            if 'restriction:conditional' in tags:return 'inactive',None
            if any(k.startswith('restriction:') for k in tags):
                if any(k+':conditional' in tags for k in mode_keys):return 'inactive',None
                return 'not_applicable',None
            return 'malformed',None
        return 'active',v
    except ValueError:return 'unsupported_condition',None
