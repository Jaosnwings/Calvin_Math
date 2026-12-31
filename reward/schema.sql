-- 電動時間銀行。餘額、使用分鐘數都用算的，不存（3NF）。
CREATE TABLE IF NOT EXISTS subject (
  code TEXT PRIMARY KEY,            -- zh ma en sci soc geo civ
  name TEXT NOT NULL,
  weight INTEGER NOT NULL           -- 權重：學校考卷的獎勵都再乘上它
);
CREATE TABLE IF NOT EXISTS exam_kind (
  code TEXT PRIMARY KEY,            -- school 學校考卷 / home 家裡練習卷 / word 家裡練習卷（整張應用題，只限數學）
  name TEXT NOT NULL,
  weighted INTEGER NOT NULL CHECK (weighted IN (0, 1))  -- 1：分鐘數要乘科目權重；0：每科都一樣
);
CREATE TABLE IF NOT EXISTS tier (                  -- 分級：分數到 min_points 就得 minutes（weighted 的再乘權重）
  kind TEXT NOT NULL REFERENCES exam_kind(code),   -- 參照 exam_kind.code；最低一級就是達標分數
  min_points INTEGER NOT NULL,
  minutes INTEGER NOT NULL,
  PRIMARY KEY (kind, min_points)
);
CREATE TABLE IF NOT EXISTS setting (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  home_per_day INTEGER NOT NULL     -- 家裡練習卷同一天最多幾張可以存時間；0 表示不限
);
CREATE TABLE IF NOT EXISTS score (
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL REFERENCES exam_kind(code),   -- 參照 exam_kind.code
  subject TEXT NOT NULL REFERENCES subject(code),  -- 參照 subject.code
  title TEXT NOT NULL,              -- 考卷名稱，例：第 13 回
  exam_date TEXT NOT NULL,          -- YYYY-MM-DD
  points REAL NOT NULL,             -- 考卷分數
  minutes INTEGER NOT NULL,         -- 快照：保留登記當下約定算出的分鐘數，之後改約定不影響
  created_at INTEGER NOT NULL,      -- 登記時間（epoch 秒）
  corrected_at INTEGER,             -- 確認訂正完成的時間（滿分登記時就填）；空白表示待訂正，minutes 還不能用
  UNIQUE (subject, title)                          -- 同一科同名只能登記一次（去空白、全半形的比對在程式裡做）
);
CREATE INDEX IF NOT EXISTS score_kind ON score(kind);
CREATE INDEX IF NOT EXISTS score_subject ON score(subject);
CREATE TABLE IF NOT EXISTS reward (
  code TEXT PRIMARY KEY,            -- turnin 主動交考卷 / fix 沒達標但訂正完成
  name TEXT NOT NULL,
  minutes INTEGER NOT NULL          -- 目前約定的分鐘數（再乘科目權重）
);
CREATE TABLE IF NOT EXISTS score_reward (          -- 一張學校考卷，每種小獎勵只能拿一次
  score_id INTEGER NOT NULL REFERENCES score(id) ON DELETE CASCADE,  -- 參照 score.id
  reward TEXT NOT NULL REFERENCES reward(code),    -- 參照 reward.code
  minutes INTEGER NOT NULL,         -- 快照：保留給獎勵當下約定的分鐘數
  PRIMARY KEY (score_id, reward)
);
CREATE INDEX IF NOT EXISTS score_reward_reward ON score_reward(reward);
CREATE TABLE IF NOT EXISTS photo (                 -- 考卷照片（證據）；刪考卷時一起刪
  id INTEGER PRIMARY KEY,
  score_id INTEGER NOT NULL REFERENCES score(id) ON DELETE CASCADE,  -- 參照 score.id
  stage TEXT NOT NULL CHECK (stage IN ('graded','fixed')),           -- graded 批改照 / fixed 訂正照
  added_at INTEGER NOT NULL,        -- 附上的時間（epoch 秒）
  image BLOB NOT NULL               -- 照片本體；格式由檔頭判斷，不另存。放最後一欄，查清單時不必讀到
);
CREATE INDEX IF NOT EXISTS photo_score ON photo(score_id);
CREATE TABLE IF NOT EXISTS coin (                  -- 孩子按收取的時間（收了才能玩）；刪考卷時一起刪
  score_id INTEGER PRIMARY KEY REFERENCES score(id) ON DELETE CASCADE,  -- 參照 score.id
  minutes INTEGER NOT NULL          -- 快照：保留孩子按收取當下，這張考卷已收的分鐘數，只增不減
);
CREATE TABLE IF NOT EXISTS play (
  id INTEGER PRIMARY KEY,
  started_at INTEGER NOT NULL,      -- 按開始的時間（epoch 秒）
  max_minutes INTEGER NOT NULL,     -- 快照：按開始當下最多能玩幾分鐘，用完就自動結束
  ended_at INTEGER,                 -- 按結束的時間；空白表示還在玩
  approved_minutes INTEGER,         -- 家長核准的扣款分鐘數（可和計時不同）；空白表示待審核
  reviewed_at INTEGER               -- 家長審核時間
);
CREATE TABLE IF NOT EXISTS bonus (                 -- 家長特別加的時間：不是考卷獎勵，直接可以用，不用收取
  id INTEGER PRIMARY KEY AUTOINCREMENT,            -- 刪掉的編號不重用
  note TEXT NOT NULL,               -- 原因，例：爸爸特別加
  minutes INTEGER NOT NULL CHECK (minutes > 0),
  created_at INTEGER NOT NULL       -- 登記時間（epoch 秒）
);
INSERT OR IGNORE INTO subject VALUES ('zh','國文',5),('ma','數學',5),('en','英文',4),
  ('sci','自然',1),('soc','社會',1),('geo','地理',1),('civ','公民',1);
INSERT OR IGNORE INTO exam_kind VALUES ('school','學校考卷',1),('home','家裡練習卷',0),
  ('word','家裡練習卷（整張應用題）',0);
INSERT OR IGNORE INTO setting VALUES (1,0);
-- 舊版的練習卷分級（只有 80 分 10 分鐘、沒被改過）換一次新值；換過就記在 user_version，之後不再動
DELETE FROM tier WHERE kind='home' AND (SELECT user_version FROM pragma_user_version)=0
  AND (SELECT group_concat(min_points||':'||minutes) FROM tier WHERE kind='home')='80:10';
INSERT INTO tier SELECT * FROM (VALUES ('school',70,5),('school',80,6),('school',90,8),
  ('home',80,20),('home',90,30),('home',100,60),('word',80,30),('word',90,45),('word',100,90))
  WHERE NOT EXISTS (SELECT 1 FROM tier WHERE kind=column1);     -- 整種都沒有分級才補
PRAGMA user_version=1;
INSERT OR IGNORE INTO reward VALUES ('turnin','主動交考卷',1),('fix','訂正完成',2);
