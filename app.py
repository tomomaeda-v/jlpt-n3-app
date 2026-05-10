from flask import Flask, render_template, request, session, redirect, url_for, jsonify, g
import sqlite3
import hashlib
import json
import os
import tempfile
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'ys-talent-jlpt-n3-secret-2024')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB

# ─── Database configuration ──────────────────────────────────────────────────
# DATABASE_URL is set on Render (PostgreSQL). Without it we fall back to local SQLite.
DATABASE = 'jlpt_n3.db'
DATABASE_URL = os.environ.get('DATABASE_URL', '')
# Render uses 'postgres://' but psycopg2 expects 'postgresql://'
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
USE_POSTGRES = DATABASE_URL.startswith('postgresql')

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras

# Use /tmp on Render (only writable location), local 'uploads' folder otherwise
UPLOAD_FOLDER = '/tmp' if os.environ.get('RENDER') else os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

CATEGORIES = ['基本動詞', '形容詞', '日常名詞', '副詞', '音声教材', 'その他']

N3_SEED = [
    # 基本動詞
    {"japanese": "集める", "reading": "あつめる", "vietnamese": "thu thập / tập hợp", "category": "基本動詞"},
    {"japanese": "調べる", "reading": "しらべる", "vietnamese": "điều tra / tìm hiểu", "category": "基本動詞"},
    {"japanese": "続ける", "reading": "つづける", "vietnamese": "tiếp tục", "category": "基本動詞"},
    {"japanese": "変わる", "reading": "かわる", "vietnamese": "thay đổi (tự thân)", "category": "基本動詞"},
    {"japanese": "変える", "reading": "かえる", "vietnamese": "thay đổi (chủ động)", "category": "基本動詞"},
    {"japanese": "決める", "reading": "きめる", "vietnamese": "quyết định", "category": "基本動詞"},
    {"japanese": "感じる", "reading": "かんじる", "vietnamese": "cảm thấy", "category": "基本動詞"},
    {"japanese": "育てる", "reading": "そだてる", "vietnamese": "nuôi dưỡng / giáo dục", "category": "基本動詞"},
    {"japanese": "比べる", "reading": "くらべる", "vietnamese": "so sánh", "category": "基本動詞"},
    {"japanese": "諦める", "reading": "あきらめる", "vietnamese": "từ bỏ / bỏ cuộc", "category": "基本動詞"},
    {"japanese": "驚く", "reading": "おどろく", "vietnamese": "ngạc nhiên", "category": "基本動詞"},
    {"japanese": "悩む", "reading": "なやむ", "vietnamese": "phân vân / lo lắng", "category": "基本動詞"},
    {"japanese": "頑張る", "reading": "がんばる", "vietnamese": "cố gắng / nỗ lực", "category": "基本動詞"},
    {"japanese": "慣れる", "reading": "なれる", "vietnamese": "quen với / thích nghi", "category": "基本動詞"},
    {"japanese": "迷う", "reading": "まよう", "vietnamese": "do dự / lạc đường", "category": "基本動詞"},
    {"japanese": "伝える", "reading": "つたえる", "vietnamese": "truyền đạt / thông báo", "category": "基本動詞"},
    {"japanese": "選ぶ", "reading": "えらぶ", "vietnamese": "lựa chọn", "category": "基本動詞"},
    {"japanese": "断る", "reading": "ことわる", "vietnamese": "từ chối", "category": "基本動詞"},
    {"japanese": "認める", "reading": "みとめる", "vietnamese": "công nhận / thừa nhận", "category": "基本動詞"},
    {"japanese": "気づく", "reading": "きづく", "vietnamese": "nhận ra / chú ý", "category": "基本動詞"},

    # 形容詞
    {"japanese": "便利", "reading": "べんり", "vietnamese": "tiện lợi", "category": "形容詞"},
    {"japanese": "親切", "reading": "しんせつ", "vietnamese": "tốt bụng / thân thiện", "category": "形容詞"},
    {"japanese": "丁寧", "reading": "ていねい", "vietnamese": "lịch sự / cẩn thận", "category": "形容詞"},
    {"japanese": "複雑", "reading": "ふくざつ", "vietnamese": "phức tạp", "category": "形容詞"},
    {"japanese": "簡単", "reading": "かんたん", "vietnamese": "đơn giản / dễ dàng", "category": "形容詞"},
    {"japanese": "重要", "reading": "じゅうよう", "vietnamese": "quan trọng", "category": "形容詞"},
    {"japanese": "特別", "reading": "とくべつ", "vietnamese": "đặc biệt", "category": "形容詞"},
    {"japanese": "普通", "reading": "ふつう", "vietnamese": "bình thường", "category": "形容詞"},
    {"japanese": "面倒", "reading": "めんどう", "vietnamese": "phiền phức / rắc rối", "category": "形容詞"},
    {"japanese": "正直", "reading": "しょうじき", "vietnamese": "thành thật / trung thực", "category": "形容詞"},
    {"japanese": "自由", "reading": "じゆう", "vietnamese": "tự do", "category": "形容詞"},
    {"japanese": "安全", "reading": "あんぜん", "vietnamese": "an toàn", "category": "形容詞"},
    {"japanese": "危険", "reading": "きけん", "vietnamese": "nguy hiểm", "category": "形容詞"},
    {"japanese": "正確", "reading": "せいかく", "vietnamese": "chính xác", "category": "形容詞"},
    {"japanese": "柔軟", "reading": "じゅうなん", "vietnamese": "linh hoạt / mềm dẻo", "category": "形容詞"},

    # 日常名詞
    {"japanese": "経験", "reading": "けいけん", "vietnamese": "kinh nghiệm", "category": "日常名詞"},
    {"japanese": "将来", "reading": "しょうらい", "vietnamese": "tương lai", "category": "日常名詞"},
    {"japanese": "環境", "reading": "かんきょう", "vietnamese": "môi trường", "category": "日常名詞"},
    {"japanese": "社会", "reading": "しゃかい", "vietnamese": "xã hội", "category": "日常名詞"},
    {"japanese": "文化", "reading": "ぶんか", "vietnamese": "văn hóa", "category": "日常名詞"},
    {"japanese": "機会", "reading": "きかい", "vietnamese": "cơ hội", "category": "日常名詞"},
    {"japanese": "目的", "reading": "もくてき", "vietnamese": "mục đích", "category": "日常名詞"},
    {"japanese": "理由", "reading": "りゆう", "vietnamese": "lý do", "category": "日常名詞"},
    {"japanese": "意見", "reading": "いけん", "vietnamese": "ý kiến", "category": "日常名詞"},
    {"japanese": "問題", "reading": "もんだい", "vietnamese": "vấn đề", "category": "日常名詞"},
    {"japanese": "情報", "reading": "じょうほう", "vietnamese": "thông tin", "category": "日常名詞"},
    {"japanese": "影響", "reading": "えいきょう", "vietnamese": "ảnh hưởng", "category": "日常名詞"},
    {"japanese": "気持ち", "reading": "きもち", "vietnamese": "cảm giác / tâm trạng", "category": "日常名詞"},
    {"japanese": "心配", "reading": "しんぱい", "vietnamese": "lo lắng / lo ngại", "category": "日常名詞"},
    {"japanese": "努力", "reading": "どりょく", "vietnamese": "nỗ lực / cố gắng", "category": "日常名詞"},
    {"japanese": "成功", "reading": "せいこう", "vietnamese": "thành công", "category": "日常名詞"},
    {"japanese": "失敗", "reading": "しっぱい", "vietnamese": "thất bại", "category": "日常名詞"},
    {"japanese": "生活", "reading": "せいかつ", "vietnamese": "cuộc sống / sinh hoạt", "category": "日常名詞"},
    {"japanese": "自然", "reading": "しぜん", "vietnamese": "tự nhiên", "category": "日常名詞"},
    {"japanese": "地域", "reading": "ちいき", "vietnamese": "khu vực / địa phương", "category": "日常名詞"},
    {"japanese": "現在", "reading": "げんざい", "vietnamese": "hiện tại", "category": "日常名詞"},
    {"japanese": "以前", "reading": "いぜん", "vietnamese": "trước đây", "category": "日常名詞"},
    {"japanese": "理解", "reading": "りかい", "vietnamese": "hiểu / lý giải", "category": "日常名詞"},
    {"japanese": "連絡", "reading": "れんらく", "vietnamese": "liên lạc / thông báo", "category": "日常名詞"},
    {"japanese": "関係", "reading": "かんけい", "vietnamese": "quan hệ / liên quan", "category": "日常名詞"},
    {"japanese": "様子", "reading": "ようす", "vietnamese": "tình trạng / vẻ ngoài", "category": "日常名詞"},
    {"japanese": "能力", "reading": "のうりょく", "vietnamese": "năng lực / khả năng", "category": "日常名詞"},
    {"japanese": "性格", "reading": "せいかく", "vietnamese": "tính cách", "category": "日常名詞"},
    {"japanese": "習慣", "reading": "しゅうかん", "vietnamese": "thói quen", "category": "日常名詞"},
    {"japanese": "予定", "reading": "よてい", "vietnamese": "kế hoạch / lịch trình", "category": "日常名詞"},
    {"japanese": "注意", "reading": "ちゅうい", "vietnamese": "chú ý / cảnh báo", "category": "日常名詞"},

    # 副詞
    {"japanese": "必ず", "reading": "かならず", "vietnamese": "chắc chắn / nhất định", "category": "副詞"},
    {"japanese": "やはり", "reading": "やはり", "vietnamese": "đúng là / vẫn vậy / quả nhiên", "category": "副詞"},
    {"japanese": "さらに", "reading": "さらに", "vietnamese": "hơn nữa / thêm vào đó", "category": "副詞"},
    {"japanese": "なかなか", "reading": "なかなか", "vietnamese": "khó / mãi không (phủ định)", "category": "副詞"},
    {"japanese": "だんだん", "reading": "だんだん", "vietnamese": "dần dần / từ từ", "category": "副詞"},
    {"japanese": "ちょうど", "reading": "ちょうど", "vietnamese": "đúng / vừa đúng / chính xác", "category": "副詞"},
    {"japanese": "ほとんど", "reading": "ほとんど", "vietnamese": "hầu hết / gần như", "category": "副詞"},
    {"japanese": "できるだけ", "reading": "できるだけ", "vietnamese": "hết sức có thể / càng nhiều càng tốt", "category": "副詞"},
    {"japanese": "もし", "reading": "もし", "vietnamese": "nếu / giả sử", "category": "副詞"},
    {"japanese": "ぜひ", "reading": "ぜひ", "vietnamese": "nhất định / xin hãy", "category": "副詞"},
]


# ─── DB helpers ───────────────────────────────────────────────────────────────
# A thin wrapper so the rest of the code can keep using sqlite3-style API
# (db.execute('... ?', params), db.executescript(...), db.commit(), .fetchone()/.fetchall())
# regardless of whether we're on SQLite or PostgreSQL.

class _DBConnection:
    def __init__(self):
        if USE_POSTGRES:
            self._raw = psycopg2.connect(DATABASE_URL)
        else:
            self._raw = sqlite3.connect(DATABASE)
            self._raw.row_factory = sqlite3.Row

    def execute(self, query, params=()):
        if USE_POSTGRES:
            # SQLite uses ? placeholders, psycopg2 uses %s
            query = query.replace('?', '%s')
            cur = self._raw.cursor(cursor_factory=psycopg2.extras.DictCursor)
            cur.execute(query, params)
            return cur  # DictCursor: rows support both row[0] and row['name']
        return self._raw.execute(query, params)

    def executescript(self, script):
        if USE_POSTGRES:
            # Translate SQLite-only schema syntax for PostgreSQL
            script = script.replace('INTEGER PRIMARY KEY AUTOINCREMENT', 'SERIAL PRIMARY KEY')
            cur = self._raw.cursor()
            cur.execute(script)
        else:
            self._raw.executescript(script)

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()

    def close(self):
        self._raw.close()


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = _DBConnection()
    return db


# Both backends raise IntegrityError on UNIQUE-constraint violations,
# but the exception class differs. Use a tuple so `except` matches either.
if USE_POSTGRES:
    IntegrityError = (sqlite3.IntegrityError, psycopg2.IntegrityError)
else:
    IntegrityError = sqlite3.IntegrityError


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name  TEXT NOT NULL,
                is_admin      INTEGER DEFAULT 0,
                created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS vocabulary (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                japanese    TEXT NOT NULL,
                reading     TEXT NOT NULL,
                vietnamese  TEXT NOT NULL,
                category    TEXT NOT NULL DEFAULT 'その他',
                source      TEXT DEFAULT 'manual',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS quiz_results (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                word_id     INTEGER NOT NULL,
                is_correct  INTEGER NOT NULL,
                answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (word_id) REFERENCES vocabulary(id)
            );
        ''')
        # Create default admin
        if not db.execute("SELECT id FROM users WHERE username='admin'").fetchone():
            pw = hashlib.sha256('admin123'.encode()).hexdigest()
            db.execute(
                "INSERT INTO users (username, password_hash, display_name, is_admin) VALUES (?,?,?,1)",
                ('admin', pw, '管理者')
            )
        # Seed N3 vocabulary if table is empty
        if not db.execute("SELECT id FROM vocabulary LIMIT 1").fetchone():
            for w in N3_SEED:
                db.execute(
                    "INSERT INTO vocabulary (japanese, reading, vietnamese, category, source) VALUES (?,?,?,?,?)",
                    (w['japanese'], w['reading'], w['vietnamese'], w['category'], 'seed')
                )
        db.commit()


# ─── Auth decorators ──────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ─── Routes: Auth ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('admin') if session.get('is_admin') else url_for('dashboard'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        pw_hash  = hashlib.sha256(request.form.get('password', '').encode()).hexdigest()
        user = get_db().execute(
            'SELECT * FROM users WHERE username=? AND password_hash=?', (username, pw_hash)
        ).fetchone()
        if user:
            session.update(user_id=user['id'], username=user['username'],
                           display_name=user['display_name'], is_admin=bool(user['is_admin']))
            return redirect(url_for('admin') if user['is_admin'] else url_for('dashboard'))
        error = 'ユーザー名またはパスワードが間違っています。'
    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username     = request.form.get('username', '').strip()
        password     = request.form.get('password', '')
        display_name = request.form.get('display_name', '').strip()
        if not username or not password or not display_name:
            error = 'すべての項目を入力してください。'
        elif len(password) < 4:
            error = 'パスワードは4文字以上で入力してください。'
        else:
            pw_hash = hashlib.sha256(password.encode()).hexdigest()
            try:
                db = get_db()
                db.execute(
                    'INSERT INTO users (username, password_hash, display_name) VALUES (?,?,?)',
                    (username, pw_hash, display_name)
                )
                db.commit()
                return redirect(url_for('login'))
            except IntegrityError:
                error = 'そのユーザー名はすでに使用されています。'
    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ─── Routes: Student ──────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    db  = get_db()
    uid = session['user_id']

    total   = db.execute('SELECT COUNT(*) FROM quiz_results WHERE user_id=?', (uid,)).fetchone()[0]
    correct = db.execute('SELECT COUNT(*) FROM quiz_results WHERE user_id=? AND is_correct=1', (uid,)).fetchone()[0]
    attempted_words = db.execute(
        'SELECT COUNT(DISTINCT word_id) FROM quiz_results WHERE user_id=?', (uid,)
    ).fetchone()[0]
    total_words = db.execute('SELECT COUNT(*) FROM vocabulary').fetchone()[0]
    accuracy = round(correct / total * 100, 1) if total else 0

    # NOTE: SQL aliases in HAVING aren't portable to PostgreSQL — repeat the expression.
    weak_rows = db.execute('''
        SELECT word_id, SUM(is_correct) AS c, SUM(1-is_correct) AS w
        FROM quiz_results WHERE user_id=?
        GROUP BY word_id
        HAVING SUM(1-is_correct) > SUM(is_correct)
        ORDER BY SUM(1-is_correct) DESC LIMIT 5
    ''', (uid,)).fetchall()

    weak_words = []
    for row in weak_rows:
        word = db.execute('SELECT * FROM vocabulary WHERE id=?', (row['word_id'],)).fetchone()
        if word:
            weak_words.append({'word': dict(word), 'correct': row['c'], 'wrong': row['w']})

    return render_template('dashboard.html',
        total=total, correct=correct, accuracy=accuracy,
        attempted_words=attempted_words, total_words=total_words,
        weak_words=weak_words
    )


@app.route('/learn')
@login_required
def learn():
    db  = get_db()
    cat = request.args.get('category', 'all')
    if cat == 'all':
        rows = db.execute('SELECT * FROM vocabulary ORDER BY category, id').fetchall()
    else:
        rows = db.execute('SELECT * FROM vocabulary WHERE category=? ORDER BY id', (cat,)).fetchall()
    words = [dict(r) for r in rows]
    cats  = [r[0] for r in db.execute('SELECT DISTINCT category FROM vocabulary ORDER BY category').fetchall()]
    return render_template('learn.html',
        words_json=json.dumps(words, ensure_ascii=False),
        categories=cats, current_category=cat
    )


@app.route('/quiz')
@login_required
def quiz():
    db  = get_db()
    cat = request.args.get('category', 'all')
    if cat == 'all':
        rows = db.execute('SELECT * FROM vocabulary ORDER BY RANDOM()').fetchall()
    else:
        rows = db.execute('SELECT * FROM vocabulary WHERE category=? ORDER BY RANDOM()', (cat,)).fetchall()
    all_rows = db.execute('SELECT * FROM vocabulary').fetchall()
    words    = [dict(r) for r in rows]
    all_words = [dict(r) for r in all_rows]
    cats = [r[0] for r in db.execute('SELECT DISTINCT category FROM vocabulary ORDER BY category').fetchall()]
    return render_template('quiz.html',
        words_json=json.dumps(words, ensure_ascii=False),
        all_words_json=json.dumps(all_words, ensure_ascii=False),
        categories=cats, current_category=cat
    )


@app.route('/api/save_results', methods=['POST'])
@login_required
def save_results():
    data = request.get_json()
    if not data or 'results' not in data:
        return jsonify(error='Invalid data'), 400
    db  = get_db()
    uid = session['user_id']
    for r in data['results']:
        db.execute(
            'INSERT INTO quiz_results (user_id, word_id, is_correct) VALUES (?,?,?)',
            (uid, r['word_id'], 1 if r['is_correct'] else 0)
        )
    db.commit()
    return jsonify(success=True)


# ─── Routes: Admin ────────────────────────────────────────────────────────────

@app.route('/admin')
@admin_required
def admin():
    db = get_db()
    students = db.execute(
        'SELECT id, username, display_name, created_at FROM users WHERE is_admin=0 ORDER BY created_at DESC'
    ).fetchall()

    student_stats = []
    for s in students:
        total   = db.execute('SELECT COUNT(*) FROM quiz_results WHERE user_id=?', (s['id'],)).fetchone()[0]
        correct = db.execute('SELECT COUNT(*) FROM quiz_results WHERE user_id=? AND is_correct=1', (s['id'],)).fetchone()[0]
        last    = db.execute('SELECT MAX(answered_at) FROM quiz_results WHERE user_id=?', (s['id'],)).fetchone()[0]
        student_stats.append({
            'id': s['id'], 'username': s['username'], 'display_name': s['display_name'],
            'total': total, 'correct': correct,
            'accuracy': round(correct / total * 100, 1) if total else 0,
            'last_activity': last
        })

    # Hardest words (lowest accuracy, min 3 attempts)
    # NOTE: HAVING/ORDER BY use the expressions directly for PostgreSQL compatibility.
    word_rows = db.execute('''
        SELECT v.id, v.japanese, v.reading, v.vietnamese, v.category,
               SUM(qr.is_correct) AS c, COUNT(*) AS t
        FROM vocabulary v
        JOIN quiz_results qr ON qr.word_id = v.id
        GROUP BY v.id, v.japanese, v.reading, v.vietnamese, v.category
        HAVING COUNT(*) >= 3
        ORDER BY CAST(SUM(qr.is_correct) AS REAL) / COUNT(*) ASC
        LIMIT 10
    ''').fetchall()
    word_stats = [{'word': dict(r), 'correct': r['c'], 'total': r['t'],
                   'accuracy': round(r['c'] / r['t'] * 100, 1)} for r in word_rows]

    total_vocab = db.execute('SELECT COUNT(*) FROM vocabulary').fetchone()[0]

    return render_template('admin.html',
        student_stats=student_stats, word_stats=word_stats,
        total_students=len(students), total_vocab=total_vocab
    )


@app.route('/admin/student/<int:student_id>')
@admin_required
def admin_student(student_id):
    db      = get_db()
    student = db.execute('SELECT id, username, display_name FROM users WHERE id=?', (student_id,)).fetchone()
    if not student:
        return redirect(url_for('admin'))

    rows = db.execute('''
        SELECT v.id, v.japanese, v.reading, v.vietnamese, v.category,
               SUM(qr.is_correct) AS c, SUM(1-qr.is_correct) AS wr, COUNT(*) AS t
        FROM vocabulary v
        JOIN quiz_results qr ON qr.word_id = v.id
        WHERE qr.user_id=?
        GROUP BY v.id, v.japanese, v.reading, v.vietnamese, v.category
        ORDER BY CAST(SUM(qr.is_correct) AS REAL)/COUNT(*) ASC
    ''', (student_id,)).fetchall()

    word_progress = [{'word': dict(r), 'correct': r['c'], 'wrong': r['wr'], 'total': r['t'],
                      'accuracy': round(r['c'] / r['t'] * 100, 1)} for r in rows]

    total_att = sum(x['total'] for x in word_progress)
    total_cor = sum(x['correct'] for x in word_progress)
    overall_ac = round(total_cor / total_att * 100, 1) if total_att else 0

    return render_template('admin_student.html',
        student=student, word_progress=word_progress,
        total_attempts=total_att, total_correct=total_cor, overall_accuracy=overall_ac
    )


@app.route('/admin/vocabulary')
@admin_required
def admin_vocabulary():
    db   = get_db()
    cat  = request.args.get('category', 'all')
    if cat == 'all':
        words = db.execute('SELECT * FROM vocabulary ORDER BY category, id DESC').fetchall()
    else:
        words = db.execute('SELECT * FROM vocabulary WHERE category=? ORDER BY id DESC', (cat,)).fetchall()
    cats = [r[0] for r in db.execute('SELECT DISTINCT category FROM vocabulary ORDER BY category').fetchall()]
    total = db.execute('SELECT COUNT(*) FROM vocabulary').fetchone()[0]
    return render_template('admin_vocab.html',
        words=[dict(w) for w in words], categories=cats,
        current_category=cat, total=total, all_categories=CATEGORIES
    )


@app.route('/admin/vocabulary/add', methods=['POST'])
@admin_required
def admin_vocabulary_add():
    japanese   = request.form.get('japanese', '').strip()
    reading    = request.form.get('reading', '').strip()
    vietnamese = request.form.get('vietnamese', '').strip()
    category   = request.form.get('category', 'その他').strip()
    if japanese and reading and vietnamese:
        db = get_db()
        db.execute(
            'INSERT INTO vocabulary (japanese, reading, vietnamese, category) VALUES (?,?,?,?)',
            (japanese, reading, vietnamese, category)
        )
        db.commit()
    return redirect(url_for('admin_vocabulary'))


@app.route('/admin/vocabulary/delete/<int:word_id>', methods=['POST'])
@admin_required
def admin_vocabulary_delete(word_id):
    db = get_db()
    db.execute('DELETE FROM quiz_results WHERE word_id=?', (word_id,))
    db.execute('DELETE FROM vocabulary WHERE id=?', (word_id,))
    db.commit()
    return redirect(request.referrer or url_for('admin_vocabulary'))


@app.route('/admin/vocabulary/import', methods=['POST'])
@admin_required
def admin_vocabulary_import():
    data = request.get_json()
    if not data or 'words' not in data:
        return jsonify(error='Invalid data'), 400
    db = get_db()
    imported = 0
    for w in data['words']:
        japanese   = str(w.get('japanese', '')).strip()
        reading    = str(w.get('reading', '')).strip()
        vietnamese = str(w.get('vietnamese', '')).strip()
        category   = str(w.get('category', '音声教材')).strip()
        if japanese and reading and vietnamese:
            db.execute(
                'INSERT INTO vocabulary (japanese, reading, vietnamese, category, source) VALUES (?,?,?,?,?)',
                (japanese, reading, vietnamese, category, 'audio')
            )
            imported += 1
    db.commit()
    return jsonify(success=True, imported=imported)


# ─── Routes: Audio Upload & Transcription ─────────────────────────────────────

@app.route('/admin/upload')
@admin_required
def admin_upload():
    api_key_set = bool(os.environ.get('OPENAI_API_KEY'))
    return render_template('admin_upload.html', api_key_set=api_key_set)


@app.route('/admin/transcribe', methods=['POST'])
@admin_required
def admin_transcribe():
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        return jsonify(error='OpenAI APIキーが設定されていません。環境変数 OPENAI_API_KEY を設定してください。'), 400

    if 'audio' not in request.files:
        return jsonify(error='音声ファイルが見つかりません。'), 400

    audio_file = request.files['audio']
    if not audio_file.filename:
        return jsonify(error='ファイルが選択されていません。'), 400

    allowed_ext = {'.mp3', '.mp4', '.wav', '.m4a', '.webm', '.ogg', '.flac'}
    ext = os.path.splitext(audio_file.filename)[1].lower()
    if ext not in allowed_ext:
        return jsonify(error=f'対応形式: {", ".join(allowed_ext)}'), 400

    tmp_path = None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        # Unique temp file (avoids collisions on concurrent uploads)
        fd, tmp_path = tempfile.mkstemp(suffix=ext, dir=UPLOAD_FOLDER)
        os.close(fd)
        audio_file.save(tmp_path)

        # Whisper transcription
        with open(tmp_path, 'rb') as f:
            transcript = client.audio.transcriptions.create(
                model='whisper-1',
                file=f,
                language='ja'
            )
        transcribed_text = transcript.text

        # GPT: extract N3 vocabulary with Vietnamese translation
        prompt = f"""以下の日本語テキストからJLPT N3レベルの重要な単語を最大20個抽出してください。
各単語に読み方（ひらがな）とベトナム語訳をつけて、JSONのみで返してください。

テキスト:
{transcribed_text}

返答形式（JSONのみ、説明不要）:
[
  {{"japanese": "単語", "reading": "よみかた", "vietnamese": "nghĩa tiếng Việt", "category": "音声教材"}},
  ...
]"""

        response = client.chat.completions.create(
            model='gpt-4o-mini',
            messages=[{'role': 'user', 'content': prompt}],
            temperature=0.3,
        )
        raw = response.choices[0].message.content.strip()

        # Parse JSON from response
        if '```' in raw:
            raw = raw.split('```')[1]
            if raw.startswith('json'):
                raw = raw[4:]
        extracted = json.loads(raw)

        return jsonify(
            success=True,
            transcription=transcribed_text,
            words=extracted
        )

    except json.JSONDecodeError:
        return jsonify(error='GPTの返答をJSONとして解析できませんでした。再試行してください。'), 500
    except Exception as e:
        return jsonify(error=f'エラーが発生しました: {str(e)}'), 500
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# Initialize DB on module load so gunicorn (which doesn't run __main__) also triggers it.
init_db()


if __name__ == '__main__':
    # Local development. Render sets PORT and uses gunicorn (see Procfile).
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(host='0.0.0.0', port=port, debug=debug)
