from flask import Flask, render_template, request, jsonify, send_from_directory, abort
from pathlib import Path
from datetime import datetime, timedelta
import json, threading

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / 'templates' if (BASE_DIR / 'templates' / 'index.html').exists() else BASE_DIR
STATIC_DIR = BASE_DIR / 'static' if (BASE_DIR / 'static' / 'style.css').exists() and (BASE_DIR / 'static' / 'app.js').exists() else BASE_DIR
app = Flask(__name__, template_folder=str(TEMPLATE_DIR), static_folder=None)
DATA = BASE_DIR / "data.json"
LOCK = threading.Lock()
LOAN_DAYS, FINE_PER_DAY = 14, 5

DEFAULT_BOOKS = [
(101,"C Programming","E Balagurusamy","CSE","Programming"),
(102,"Data Structures","Seymour Lipschutz","CSE","Programming"),
(103,"DBMS","Raghu Ramakrishnan","CSE","Database"),
(104,"Computer Networks","Andrew Tanenbaum","CSE","Networking"),
(105,"Operating Systems","Galvin","CSE","System Software"),
(106,"Digital Electronics","Morris Mano","ECE","Electronics"),
(107,"Electronic Devices","Boylestad","ECE","Electronics"),
(108,"Microprocessors","Ramesh Gaonkar","ECE","Processors"),
(109,"Communication Systems","Simon Haykin","ECE","Communication"),
(110,"VLSI Design","Douglas Smith","ECE","Chip Design"),
(111,"Engineering Mechanics","R S Khurmi","MECH","Mechanics"),
(112,"Thermodynamics","P K Nag","MECH","Thermal Engineering"),
(113,"Fluid Mechanics","R K Bansal","MECH","Fluid Engineering"),
(114,"Machine Design","R S Khurmi","MECH","Design"),
(115,"Manufacturing Technology","P N Rao","MECH","Manufacturing"),
(116,"Engineering Mathematics","B S Grewal","S&H","Mathematics"),
(117,"Engineering Physics","P K Palanisamy","S&H","Physics"),
(118,"Engineering Chemistry","Jain and Jain","S&H","Chemistry"),
(119,"Technical English","R C Sharma","S&H","English"),
(120,"Environmental Science","Erach Bharucha","S&H","Environment")]

def load():
    if DATA.exists():
        try:
            d=json.loads(DATA.read_text(encoding='utf-8'))
            d.setdefault('books',[]); d.setdefault('students',[]); d.setdefault('issues',[])
            return d
        except (ValueError,OSError): pass
    d={'books':[{'code':x[0],'name':x[1],'author':x[2],'category':x[3],'subcategory':x[4],'quantity':1,'issued':0} for x in DEFAULT_BOOKS],
       'students':[],'issues':[],'nextIssue':1}
    save(d); return d

def save(d):
    DATA.write_text(json.dumps(d,indent=2),encoding='utf-8')

def fail(msg, code=400): return jsonify(ok=False,message=msg),code

@app.get('/health')
def health(): return jsonify(status='ok')

@app.get('/static/<path:filename>')
def static_files(filename):
    # Only serve the two frontend assets; this also supports flat GitHub uploads.
    if filename not in ('style.css', 'app.js'):
        abort(404)
    return send_from_directory(STATIC_DIR, filename)

@app.get('/')
def home(): return render_template('index.html')

@app.get('/api/state')
def state():
    with LOCK:
        d=load()
        return jsonify(ok=True,books=d['books'],students=d['students'],issues=d['issues'],
          stats={'titles':len(d['books']),'total':sum(b['quantity'] for b in d['books']),
                 'available':sum(b['quantity']-b['issued'] for b in d['books']),
                 'issued':sum(b['issued'] for b in d['books']),
                 'students':len(d['students']),
                 'pending':sum(not x['returned'] for x in d['issues'])})

@app.post('/api/books')
def add_book():
    x=request.get_json(force=True)
    try:
        code=int(x.get('code')); qty=int(x.get('quantity'))
        name=x.get('name','').strip(); author=x.get('author','').strip()
        cat=x.get('category','').strip(); sub=x.get('subcategory','').strip()
        if code<=0 or qty<=0 or not all([name,author,cat,sub]): return fail('Enter valid book details.')
    except (ValueError,TypeError): return fail('Book code and quantity must be numbers.')
    with LOCK:
        d=load()
        if any(b['code']==code for b in d['books']): return fail('Book code already exists.')
        d['books'].append(dict(code=code,name=name,author=author,category=cat,subcategory=sub,quantity=qty,issued=0)); save(d)
    return jsonify(ok=True,message='Book added.')

@app.post('/api/students')
def add_student():
    x=request.get_json(force=True)
    try: roll=int(x.get('roll'))
    except (ValueError,TypeError): return fail('Roll number must be a number.')
    name=x.get('name','').strip(); branch=x.get('branch','').strip(); phone=x.get('phone','').strip()
    if roll<=0 or not all([name,branch,phone]): return fail('Enter valid student details.')
    with LOCK:
        d=load()
        if any(s['roll']==roll for s in d['students']): return fail('Roll number already exists.')
        d['students'].append(dict(roll=roll,name=name,branch=branch,phone=phone)); save(d)
    return jsonify(ok=True,message='Student added.')

@app.post('/api/issue')
def issue():
    x=request.get_json(force=True)
    try: roll=int(x.get('roll')); code=int(x.get('code'))
    except (ValueError,TypeError): return fail('Roll number and book code must be numbers.')
    with LOCK:
        d=load(); s=next((s for s in d['students'] if s['roll']==roll),None); b=next((b for b in d['books'] if b['code']==code),None)
        if not s: return fail('Student not found. Add the student first.')
        if not b: return fail('Book not found.')
        if b['issued']>=b['quantity']: return fail('No available copy of this book.')
        now=datetime.now(); issue={'issueId':d.get('nextIssue',1),'bookCode':code,'roll':roll,'issueDate':now.isoformat(timespec='seconds'),'dueDate':(now+timedelta(days=LOAN_DAYS)).isoformat(timespec='seconds'),'returnDate':None,'returned':False,'fineAmount':0,'finePaid':False}
        d['nextIssue']=issue['issueId']+1; d['issues'].append(issue); b['issued']+=1; save(d)
    return jsonify(ok=True,message=f"Issued to {s['name']}. Due in {LOAN_DAYS} days.")

@app.post('/api/return')
def return_book():
    x=request.get_json(force=True)
    try: roll=int(x.get('roll')); code=int(x.get('code'))
    except (ValueError,TypeError): return fail('Enter numeric roll number and book code.')
    with LOCK:
        d=load(); b=next((b for b in d['books'] if b['code']==code),None)
        if not b: return fail('Book not found.')
        pending=next((i for i in sorted(d['issues'],key=lambda z:z['issueDate']) if i['roll']==roll and i['bookCode']==code and not i['returned']),None)
        if not pending: return fail('No active issue found for this student and book.')
        now=datetime.now(); due=datetime.fromisoformat(pending['dueDate']); late=max(0,(now.date()-due.date()).days); fine=late*FINE_PER_DAY
        pending.update(returned=True,returnDate=now.isoformat(timespec='seconds'),fineAmount=fine,finePaid=(fine==0)); b['issued']=max(0,b['issued']-1); save(d)
    return jsonify(ok=True,message=f"Book returned. Late days: {late}. Fine: ₹{fine}.")

@app.post('/api/fines/pay')
def pay_fine():
    x=request.get_json(force=True)
    try: roll=int(x.get('roll'))
    except (ValueError,TypeError): return fail('Roll number must be numeric.')
    with LOCK:
        d=load(); rows=[i for i in d['issues'] if i['roll']==roll and i['fineAmount']>0 and not i['finePaid']]
        if not rows: return fail('No pending fine for this student.')
        total=sum(i['fineAmount'] for i in rows)
        for i in rows: i['finePaid']=True
        save(d)
    return jsonify(ok=True,message=f'Fine payment recorded: ₹{total}.')

@app.get('/api/export')
def export_data():
    with LOCK: return jsonify(load())

if __name__=='__main__':
    load()
    app.run(host='127.0.0.1',port=5000,debug=False)
