import configparser
from pathlib import Path
from typing import Optional

import pymysql
from fastapi import FastAPI, Query

BASE_DIR = Path(__file__).resolve().parent.parent
cfg = configparser.ConfigParser()
cfg.read(BASE_DIR / 'config.ini', encoding='utf-8')
db_cfg = cfg['database'] if cfg.has_section('database') else {}

app = FastAPI(title='API Thống kê điểm sinh viên')


def get_conn():
    return pymysql.connect(
        host=db_cfg.get('host', '127.0.0.1'),
        port=int(db_cfg.get('port', 3306)),
        user=db_cfg.get('user', 'root'),
        password=db_cfg.get('password', ''),
        database=db_cfg.get('name', 'qldiem'),
        cursorclass=pymysql.cursors.DictCursor,
    )


@app.get('/api/stats/{subject_id}')
def stats(subject_id: int, class_id: Optional[int] = Query(default=None)):
    sql = """
        SELECT
            COUNT(*) AS total,
            ROUND(AVG(s.process_score * 0.4 + s.exam_score * 0.6), 2) AS avg_score,
            ROUND(MAX(s.process_score * 0.4 + s.exam_score * 0.6), 2) AS top_score,
            ROUND(MIN(s.process_score * 0.4 + s.exam_score * 0.6), 2) AS low_score,
            COALESCE(SUM(s.process_score * 0.4 + s.exam_score * 0.6 >= 4), 0) AS passed
        FROM scores s
        JOIN classes c ON c.id = s.classroom_id
        WHERE c.subject_id = %s
          AND s.process_score IS NOT NULL
          AND s.exam_score IS NOT NULL
    """
    params = [subject_id]
    if class_id is not None:
        sql += ' AND s.classroom_id = %s'
        params.append(class_id)

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            return cur.fetchone()
    finally:
        conn.close()
