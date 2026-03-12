import os
import json
import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

ROOT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)



class SpeakOpenCore:
    def __init__(self, config_path='config.json'):
        # 锁定程序根目录
        # self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.base_dir = ROOT_DIR
        self.config_path = os.path.join(self.base_dir, config_path)

        # 1. 加载配置
        self.config = self._load_config()

        # 2. 强制离线环境变量设置
        self.model_path = os.path.join(self.base_dir, "model_cache")
        self._setup_offline_mode()

        # 3. 初始化模型
        # 由于 cache_folder 指向了已下载模型的目录，SentenceTransformer 会直接加载
        print(f"正在加载本地语义引擎 (路径: {self.model_path})...")

        model_base = os.path.join(
            self.model_path,
            f"models--sentence-transformers--{self.config['model_name']}",
            "snapshots"
        )

        snapshot_dirs = os.listdir(model_base)
        model_dir = os.path.join(model_base, snapshot_dirs[0])

        self.model = SentenceTransformer(
            model_dir,
            device="cpu",
            local_files_only=True
        )

        # 4. 初始化数据库
        self.db_path = os.path.join(self.base_dir, "paths.db")
        self._init_db()

    def _load_config(self):
        """加载配置，若无则创建默认"""
        default_config = {
            "hotkey": "alt+j",
            "search_threshold": 0.4,
            "model_name": "paraphrase-multilingual-MiniLM-L12-v2"
        }
        if not os.path.exists(self.config_path):
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4, ensure_ascii=False)
            return default_config
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _setup_offline_mode(self):
        """核心：配置环境变量以实现完全离线运行"""
        # 禁止 transformers 尝试连接 HuggingFace 检查更新
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        os.environ['HF_HUB_OFFLINE'] = '1'
        # 指定模型的主目录
        os.environ['SENTENCE_TRANSFORMERS_HOME'] = self.model_path

    def _init_db(self):
        """初始化 SQLite 数据库结构"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE,
                    tags TEXT,
                    tag_vector BLOB,
                    click_count INTEGER DEFAULT 0,
                    last_opened DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()

    def add_record(self, path, tags):
        """录入路径及其语义标签"""
        path = os.path.abspath(path)
        # 离线状态下计算文本向量
        vector = self.model.encode([tags])[0].astype(np.float32).tobytes()

        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO folders (path, tags, tag_vector) 
                VALUES (?, ?, ?)
            ''', (path, tags, vector))
            conn.commit()
        print(f"记录已同步至数据库: {path}")

    def search(self, query):
        """语义搜索核心逻辑"""
        threshold = self.config.get("search_threshold", 0.4)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT path, tag_vector, click_count FROM folders")
            data = cursor.fetchall()

        if not data:
            return None

        paths = [item[0] for item in data]
        tag_embeddings = np.array([np.frombuffer(item[1], dtype=np.float32) for item in data])
        clicks = np.array([item[2] for item in data])

        # 获取搜索词向量
        query_embedding = self.model.encode([query])
        similarities = cosine_similarity(query_embedding, tag_embeddings)[0]

        # 综合计算得分 (80% 语义相似度 + 20% 点击率权重)
        max_clicks = np.max(clicks)
        click_weight = clicks / (max_clicks + 1) if max_clicks > 0 else clicks
        final_scores = (similarities * 0.8) + (click_weight * 0.2)

        best_idx = np.argmax(final_scores)
        if final_scores[best_idx] >= threshold:
            self._increment_click(paths[best_idx])
            return paths[best_idx]
        return None

    def _increment_click(self, path):
        """更新点击统计"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE folders 
                SET click_count = click_count + 1, 
                    last_opened = CURRENT_TIMESTAMP 
                WHERE path = ?
            ''', (path,))
            conn.commit()

    def get_all_records(self):
        """获取所有已存路径和标签，用于 UI 列表展示"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT path, tags FROM folders ORDER BY last_opened DESC")
                return cursor.fetchall()
        except Exception as e:
            print(f"读取数据库失败: {e}")
            return []

    def delete_record(self, path):
        """根据路径删除记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM folders WHERE path = ?", (path,))
                conn.commit()
            print(f"已从数据库删除: {path}")
            return True
        except Exception as e:
            print(f"删除失败: {e}")
            return False

# --- 测试 ---
if __name__ == "__main__":
    # 离线初始化测试
    core = SpeakOpenCore()
    print(f"离线引擎启动成功，当前热键: {core.config['hotkey']}")

    # 如果你想测试搜索功能，可以取消下面的注释
    # result = core.search("测试搜索")
    # print(f"搜索结果: {result}")