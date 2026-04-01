# app.py
import io, csv
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from config import Config
from models import db, User, Student, Faculty, Room, ClassEntry, Attendance
from sqlalchemy import func

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def is_admin_allowed():
    if not current_user.is_authenticated or not current_user.is_admin:
        return False
    allowed = app.config.get('ALLOWED_ADMIN_IPS', [])
    if not allowed:
        return True
    remote = request.remote_addr or request.environ.get('REMOTE_ADDR')
    return remote in allowed




# near top of app.py, after app created and configured
from datetime import datetime

@app.context_processor
def inject_globals():
    # now is callable in templates: use {{ now().year }}
    # config is available as a shortcut to app.config
    return {
        'now': datetime.utcnow,
        'config': app.config
    }

   

# ---------------- Public ----------------
@app.route('/')
def home():
    entries = ClassEntry.query.filter_by(published=True).order_by(ClassEntry.day_of_week, ClassEntry.start_time).all()
    schedule = {}
    for e in entries:
        schedule.setdefault(e.day_of_week, []).append(e)
    return render_template('schedule.html', schedule=schedule)

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        is_admin = True if request.form.get('admin') == 'on' else False
        if not username or not password:
            flash('Username and password required', 'danger'); return redirect(url_for('signup'))
        if User.query.filter_by(username=username).first():
            flash('Username exists', 'warning'); return redirect(url_for('signup'))
        u = User(username=username, is_admin=is_admin)
        u.set_password(password)
        db.session.add(u); db.session.commit()
        flash('Account created. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']; password = request.form['password']
        u = User.query.filter_by(username=username).first()
        if u and u.check_password(password):
            login_user(u)
            if u.is_admin and not is_admin_allowed():
                logout_user()
                flash('Admin login allowed only from onsite IPs', 'danger')
                return redirect(url_for('login'))
            flash('Logged in', 'success')
            return redirect(url_for('dashboard') if u.is_admin else url_for('home'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user(); flash('Logged out', 'info'); return redirect(url_for('home'))

# ---------------- Admin pages ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    if not current_user.is_admin or not is_admin_allowed():
        flash('Admin access required (onsite)', 'danger'); return redirect(url_for('home'))
    total_students = Student.query.count()
    total_faculty = Faculty.query.count()
    total_courses = ClassEntry.query.count()
    total_rooms = Room.query.count()
    return render_template('dashboard.html',
                           total_students=total_students,
                           total_faculty=total_faculty,
                           total_courses=total_courses,
                           total_rooms=total_rooms)

# Students
@app.route('/students', methods=['GET','POST'])
@login_required
def students_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)', 'danger'); return redirect(url_for('home'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add_manual':
            sid = request.form.get('sid','').strip()
            name = request.form.get('name','').strip()
            spec = request.form.get('specialization') or None
            if sid and name:
                if Student.query.filter_by(sid=sid).first():
                    flash('Student SID already exists','warning')
                else:
                    db.session.add(Student(sid=sid, name=name, specialization=spec))
                    db.session.commit(); flash('Student added','success')
            return redirect(url_for('students_page'))
        # CSV upload
        f = request.files.get('file')
        if f:
            stream = io.StringIO(f.stream.read().decode("utf-8"))
            reader = csv.reader(stream)
            headers = next(reader, None)
            for row in reader:
                if not row: continue
                sid = row[0].strip()
                name = row[1].strip() if len(row)>1 else sid
                spec = row[2].strip() if len(row)>2 else None
                if sid and not Student.query.filter_by(sid=sid).first():
                    db.session.add(Student(sid=sid, name=name, specialization=spec))
            db.session.commit(); flash('Students uploaded','success')
            return redirect(url_for('students_page'))
    students = Student.query.order_by(Student.sid).all()
    return render_template('students.html', students=students)

@app.route('/students/delete/<int:sid>', methods=['POST'])
@login_required
def delete_student(sid):
    if not current_user.is_admin or not is_admin_allowed(): return jsonify({'error':'forbidden'}),403
    s = Student.query.get_or_404(sid); db.session.delete(s); db.session.commit(); return jsonify({'status':'ok'})

# Faculty
@app.route('/faculty', methods=['GET','POST'])
@login_required
def faculty_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name'); email = request.form.get('email')
        if name:
            db.session.add(Faculty(name=name, email=email)); db.session.commit(); flash('Faculty added','success'); return redirect(url_for('faculty_page'))
    facs = Faculty.query.order_by(Faculty.name).all()
    return render_template('faculty.html', faculty=facs)

@app.route('/faculty/delete/<int:fid>', methods=['POST'])
@login_required
def delete_faculty(fid):
    if not current_user.is_admin or not is_admin_allowed(): return jsonify({'error':'forbidden'}),403
    f = Faculty.query.get_or_404(fid)
    ClassEntry.query.filter_by(faculty_id=f.id).update({'faculty_id':None})
    db.session.delete(f); db.session.commit()
    return jsonify({'status':'ok'})

# Rooms
@app.route('/rooms', methods=['GET','POST'])
@login_required
def rooms_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add_manual':
            room_id = request.form.get('room_id','').strip()
            try:
                capacity = int(request.form.get('capacity', '0'))
            except:
                capacity = 0
            if room_id and capacity>0:
                if Room.query.filter_by(room_id=room_id).first():
                    flash('Room exists','warning')
                else:
                    db.session.add(Room(room_id=room_id, capacity=capacity)); db.session.commit(); flash('Room added','success')
            return redirect(url_for('rooms_page'))
        # CSV upload
        f = request.files.get('file')
        if f:
            stream = io.StringIO(f.stream.read().decode("utf-8"))
            reader = csv.reader(stream)
            header = next(reader, None)
            for row in reader:
                if not row: continue
                rid = row[0].strip()
                cap = int(row[1]) if len(row)>1 and row[1].isdigit() else 0
                if rid and not Room.query.filter_by(room_id=rid).first():
                    db.session.add(Room(room_id=rid, capacity=cap))
            db.session.commit(); flash('Rooms uploaded','success'); return redirect(url_for('rooms_page'))
    rooms = Room.query.order_by(Room.room_id).all()
    return render_template('rooms.html', rooms=rooms)

@app.route('/rooms/delete/<int:rid>', methods=['POST'])
@login_required
def delete_room(rid):
    if not current_user.is_admin or not is_admin_allowed(): return jsonify({'error':'forbidden'}),403
    r = Room.query.get_or_404(rid); db.session.delete(r); db.session.commit(); return jsonify({'status':'ok'})

# Classes
@app.route('/classes', methods=['GET','POST'])
@login_required
def classes_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    if request.method == 'POST':
        code = request.form.get('course_code'); name = request.form.get('course_name')
        fac = request.form.get('faculty_id') or None
        day = request.form.get('day_of_week'); start = request.form.get('start_time'); end = request.form.get('end_time'); room = request.form.get('room')
        if code and name and day and start and end:
            entry = ClassEntry(course_code=code, course_name=name, faculty_id=int(fac) if fac else None,
                               day_of_week=day, start_time=start, end_time=end, room=room)
            db.session.add(entry); db.session.commit(); flash('Class added','success'); return redirect(url_for('classes_page'))
    entries = ClassEntry.query.order_by(ClassEntry.day_of_week, ClassEntry.start_time).all()
    facs = Faculty.query.order_by(Faculty.name).all()
    return render_template('classes.html', entries=entries, faculty=facs)

@app.route('/classes/delete/<int:cid>', methods=['POST'])
@login_required
def delete_class(cid):
    if not current_user.is_admin or not is_admin_allowed(): return jsonify({'error':'forbidden'}),403
    e = ClassEntry.query.get_or_404(cid); db.session.delete(e); db.session.commit(); return jsonify({'status':'ok'})

@app.route('/classes/swap', methods=['POST'])
@login_required
def swap_classes():
    if not current_user.is_admin or not is_admin_allowed(): return jsonify({'error':'forbidden'}),403
    a = int(request.form['a']); b = int(request.form['b'])
    ca = ClassEntry.query.get_or_404(a); cb = ClassEntry.query.get_or_404(b)
    ca.course_code, cb.course_code = cb.course_code, ca.course_code
    ca.course_name, cb.course_name = cb.course_name, ca.course_name
    ca.faculty_id, cb.faculty_id = cb.faculty_id, ca.faculty_id
    ca.day_of_week, cb.day_of_week = cb.day_of_week, ca.day_of_week
    ca.start_time, cb.start_time = cb.start_time, ca.start_time
    ca.end_time, cb.end_time = cb.end_time, ca.end_time
    ca.room, cb.room = cb.room, ca.room
    db.session.commit()
    return jsonify({'status':'ok'})

# Publish
@app.route('/publish', methods=['GET','POST'])
@login_required
def publish_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'publish_all':
            ClassEntry.query.update({'published':True}); db.session.commit(); flash('All published','success')
        elif action == 'unpublish_all':
            ClassEntry.query.update({'published':False}); db.session.commit(); flash('All unpublished','info')
        return redirect(url_for('publish_page'))
    entries = ClassEntry.query.order_by(ClassEntry.day_of_week, ClassEntry.start_time).all()
    return render_template('publish.html', entries=entries)

@app.route('/download/published.csv')
def download_published():
    entries = ClassEntry.query.filter_by(published=True).order_by(ClassEntry.day_of_week, ClassEntry.start_time).all()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['course_code','course_name','faculty','day','start','end','room'])
    for e in entries:
        fac = e.faculty.name if e.faculty else ''
        cw.writerow([e.course_code, e.course_name, fac, e.day_of_week, e.start_time, e.end_time, e.room or ''])
    mem = io.BytesIO()
    mem.write(si.getvalue().encode('utf-8'))
    mem.seek(0)
    return send_file(mem, download_name='published_schedule.csv', as_attachment=True, mimetype='text/csv')

# Attendance
@app.route('/attendance', methods=['GET','POST'])
@login_required
def attendance_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    date_str = request.args.get('date') or request.form.get('date') or date.today().isoformat()
    try:
        sel_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        sel_date = date.today()
    if request.method == 'POST':
        students = Student.query.order_by(Student.sid).all()
        Attendance.query.filter_by(date=sel_date).delete()
        db.session.flush()
        records = []
        for s in students:
            key = f"status_{s.id}"
            status = request.form.get(key)
            if status not in ('present','absent'):
                status = 'absent'
            rec = Attendance(student_id=s.id, date=sel_date, status=status)
            records.append(rec)
        if records:
            db.session.add_all(records); db.session.commit(); flash(f'Attendance saved for {sel_date.isoformat()}', 'success')
        else:
            flash('No attendance data to save', 'warning')
        return redirect(url_for('attendance_page', date=sel_date.isoformat()))
    students = Student.query.order_by(Student.sid).all()
    att_map = {a.student_id: a for a in Attendance.query.filter_by(date=sel_date).all()}
    return render_template('attendance.html', students=students, att_map=att_map, sel_date=sel_date)

@app.route('/attendance/student/<int:student_id>')
@login_required
def attendance_history(student_id):
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    s = Student.query.get_or_404(student_id)
    rows = Attendance.query.filter_by(student_id=student_id).order_by(Attendance.date.desc()).all()
    return render_template('attendance_history.html', student=s, rows=rows)

@app.route('/attendance/download')
@login_required
def attendance_download():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    date_str = request.args.get('date')
    if date_str:
        try:
            sel_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except:
            sel_date = None
    else:
        sel_date = None
    query = Attendance.query.join(Student).order_by(Attendance.date, Student.sid)
    if sel_date:
        query = query.filter(Attendance.date == sel_date)
    rows = query.all()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['date','sid','student_name','status'])
    for r in rows:
        cw.writerow([r.date.isoformat(), r.student.sid, r.student.name, r.status])
    mem = io.BytesIO()
    mem.write(si.getvalue().encode('utf-8'))
    mem.seek(0)
    return send_file(mem, download_name=f'attendance{("_"+sel_date.isoformat()) if sel_date else ""}.csv', as_attachment=True, mimetype='text/csv')

# Reports
@app.route('/reports')
@login_required
def reports_page():
    if not current_user.is_admin or not is_admin_allowed(): flash('Admin access required (onsite)','danger'); return redirect(url_for('home'))
    spec_counts = db.session.query(Student.specialization, func.count(Student.id)).group_by(Student.specialization).all()
    return render_template('reports.html', spec_counts=spec_counts)

if __name__ == '__main__':
    app.run(debug=True)
