"""Knowledge Engine — Document import, chunking, and search"""
import json
import time
import os
import re
from pathlib import Path
from typing import Optional, List, Dict, Any
from ..database import now, dict_from_row, dicts_from_rows


class KnowledgeEngine:
    """Knowledge base with FTS5 full-text search + BM25 ranking."""

    def __init__(self, db_conn):
        self.db = db_conn
        self._fts_available = self._check_fts()

    def _check_fts(self) -> bool:
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='knowledge_fts'")
            return cursor.fetchone() is not None
        except Exception:
            return False

    def import_document(self, file_path: str, title: str = None) -> dict:
        """Import a document, extract text, chunk it, and index."""
        path = Path(file_path)
        if not path.exists():
            return {"error": f"File not found: {file_path}"}

        title = title or path.stem
        ext = path.suffix.lower()
        content = ""

        try:
            if ext in ('.md', '.txt', '.csv', '.json', '.yaml', '.yml', '.py', '.js', '.ts', '.html', '.css'):
                content = path.read_text(encoding='utf-8', errors='replace')
            elif ext == '.pdf':
                content = self._extract_pdf(str(path))
            else:
                return {"error": f"Unsupported file type: {ext}"}
        except Exception as e:
            return {"error": f"Failed to read file: {e}"}

        if not content.strip():
            return {"error": "Empty content extracted"}

        # Save document record
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO knowledge_docs (title, source, file_path, doc_type, size, chunk_count, created_at) "
            "VALUES (?, ?, ?, ?, ?, 0, ?)",
            (title, str(path), str(path), ext[1:] or 'text', len(content), t),
        )
        doc_id = cursor.lastrowid

        # Chunk the content
        chunks = self._chunk_content(content, title)
        for i, chunk in enumerate(chunks):
            cursor.execute(
                "INSERT INTO knowledge_chunks (doc_id, content, heading, chunk_index, tokens) VALUES (?, ?, ?, ?, ?)",
                (doc_id, chunk["content"], chunk["heading"], i, len(chunk["content"]) // 4),
            )
            chunk_id = cursor.lastrowid

            # Index in FTS5
            if self._fts_available:
                try:
                    cursor.execute(
                        "INSERT INTO knowledge_fts (content, heading, doc_id) VALUES (?, ?, ?)",
                        (chunk["content"], chunk["heading"], str(doc_id)),
                    )
                except Exception:
                    pass

        # Update chunk count
        cursor.execute("UPDATE knowledge_docs SET chunk_count = ? WHERE id = ?", (len(chunks), doc_id))
        self.db.commit()

        return {
            "id": doc_id,
            "title": title,
            "chunks": len(chunks),
            "size": len(content),
        }

    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF using PyMuPDF."""
        try:
            import fitz
            doc = fitz.open(file_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except ImportError:
            return f"[PyMuPDF not available, raw content from {file_path}]"
        except Exception as e:
            return f"[PDF extraction error: {e}]"

    def _chunk_content(self, content: str, title: str) -> list:
        """Smart chunking by headings."""
        chunks = []
        lines = content.split('\n')
        current_heading = title
        current_chunk = []
        current_size = 0
        max_chunk_size = 2000  # ~500 tokens

        for line in lines:
            # Detect headings
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if heading_match:
                # Save current chunk
                if current_chunk:
                    chunks.append({
                        "heading": current_heading,
                        "content": '\n'.join(current_chunk).strip(),
                    })
                    current_chunk = []
                    current_size = 0
                current_heading = heading_match.group(2)

            current_chunk.append(line)
            current_size += len(line)

            # Force split on large chunks
            if current_size > max_chunk_size and any(c in line for c in ('.', '。', '!', '！', '?', '？')):
                chunks.append({
                    "heading": current_heading,
                    "content": '\n'.join(current_chunk).strip(),
                })
                current_chunk = []
                current_size = 0

        # Last chunk
        if current_chunk:
            chunks.append({
                "heading": current_heading,
                "content": '\n'.join(current_chunk).strip(),
            })

        return chunks

    def search(self, query: str, limit: int = 20, semantic: bool = False, filters: dict = None) -> list:
        """Search knowledge base — FTS5 first, fallback to LIKE."""
        results = []

        if self._fts_available:
            results = self._fts_search(query, limit)
        else:
            results = self._like_search(query, limit)

        # Apply filters
        if filters:
            results = self._apply_filters(results, filters)

        # Add BM25 ranking
        results = self._bm25_rank(results, query)

        return results[:limit]

    def _apply_filters(self, results: list, filters: dict) -> list:
        """Filter search results by doc_type, tag, date range."""
        filtered = []
        doc_type = filters.get("doc_type")
        tag = filters.get("tag")
        date_from = filters.get("date_from")
        date_to = filters.get("date_to")

        for r in results:
            # doc_type filter
            if doc_type and r.get("doc_type") != doc_type:
                continue
            # date filter — check doc creation date via join
            if date_from or date_to:
                cursor = self.db.cursor()
                cursor.execute("SELECT created_at FROM knowledge_docs WHERE id = ?", (r["doc_id"],))
                row = cursor.fetchone()
                if row:
                    t = row["created_at"]
                    if date_from and t < date_from:
                        continue
                    if date_to and t > date_to:
                        continue
            # tag filter — check if chunk has the tag
            if tag:
                cursor = self.db.cursor()
                cursor.execute(
                    "SELECT 1 FROM knowledge_tags WHERE chunk_id = ? AND tag = ?",
                    (r["id"], tag.lower().strip()),
                )
                if not cursor.fetchone():
                    continue
            filtered.append(r)

        return filtered

    def _fts_search(self, query: str, limit: int) -> list:
        """FTS5 full-text search."""
        cursor = self.db.cursor()
        # Sanitize FTS5 query
        fts_query = ' OR '.join(query.split()[:10])
        try:
            cursor.execute("""
                SELECT kc.*, kd.title as doc_title, kd.source as doc_source, kd.doc_type
                FROM knowledge_fts kf
                JOIN knowledge_chunks kc ON kc.id = kf.rowid
                JOIN knowledge_docs kd ON kd.id = kc.doc_id
                WHERE knowledge_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (fts_query, limit * 2))
            return dicts_from_rows(cursor.fetchall())
        except Exception:
            return self._like_search(query, limit)

    def _like_search(self, query: str, limit: int) -> list:
        """Fallback LIKE search."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT kc.*, kd.title as doc_title, kd.source as doc_source, kd.doc_type
            FROM knowledge_chunks kc
            JOIN knowledge_docs kd ON kd.id = kc.doc_id
            WHERE kc.content LIKE ? OR kc.heading LIKE ?
            ORDER BY kc.id
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", limit * 2))
        return dicts_from_rows(cursor.fetchall())

    def _bm25_rank(self, results: list, query: str) -> list:
        """Simple BM25-like ranking."""
        if not results or not query:
            return results

        terms = query.lower().split()
        avg_doc_len = sum(len(r.get("content", "")) for r in results) / max(len(results), 1)
        k1 = 1.5
        b = 0.75
        N = len(results)

        scored = []
        for r in results:
            content = (r.get("content", "") + " " + r.get("heading", "")).lower()
            doc_len = len(content)
            score = 0.0
            for term in terms:
                tf = content.count(term)
                if tf > 0:
                    idf = max(0, (N - tf + 0.5) / (tf + 0.5))
                    score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avg_doc_len))
            r["bm25_score"] = round(score, 4)
            scored.append(r)

        scored.sort(key=lambda x: x["bm25_score"], reverse=True)
        return scored

    def list_docs(self, limit: int = 50, offset: int = 0) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_docs ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return dicts_from_rows(cursor.fetchall())

    def get_doc(self, doc_id: int) -> Optional[dict]:
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM knowledge_docs WHERE id = ?", (doc_id,))
        doc = dict_from_row(cursor.fetchone())
        if doc:
            cursor.execute(
                "SELECT * FROM knowledge_chunks WHERE doc_id = ? ORDER BY chunk_index",
                (doc_id,),
            )
            doc["chunks"] = dicts_from_rows(cursor.fetchall())
        return doc

    def delete_doc(self, doc_id: int) -> bool:
        cursor = self.db.cursor()
        if self._fts_available:
            try:
                cursor.execute("DELETE FROM knowledge_fts WHERE doc_id = ?", (str(doc_id),))
            except Exception:
                pass
        cursor.execute("DELETE FROM knowledge_docs WHERE id = ?", (doc_id,))
        self.db.commit()
        return cursor.rowcount > 0

    def import_text(self, title: str, content: str, source: str = "manual", tags: list = None) -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO knowledge_docs (title, source, doc_type, size, created_at) VALUES (?, ?, 'text', ?, ?)",
            (title, source, len(content), t),
        )
        doc_id = cursor.lastrowid
        chunks = self._chunk_content(content, title)
        for i, chunk in enumerate(chunks):
            cursor.execute(
                "INSERT INTO knowledge_chunks (doc_id, content, heading, chunk_index, tokens) VALUES (?, ?, ?, ?, ?)",
                (doc_id, chunk["content"], chunk["heading"], i, len(chunk["content"]) // 4),
            )
            chunk_id = cursor.lastrowid
            if self._fts_available:
                try:
                    cursor.execute(
                        "INSERT INTO knowledge_fts (content, heading, doc_id) VALUES (?, ?, ?)",
                        (chunk["content"], chunk["heading"], str(doc_id)),
                    )
                except Exception:
                    pass
        cursor.execute("UPDATE knowledge_docs SET chunk_count = ? WHERE id = ?", (len(chunks), doc_id))
        self.db.commit()
        return {"id": doc_id, "chunks": len(chunks)}

    def get_stats(self) -> dict:
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM knowledge_docs")
        docs = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM knowledge_chunks")
        chunks = cursor.fetchone()["c"]
        # Folder stats
        cursor.execute("""
            SELECT doc_type, COUNT(*) as c FROM knowledge_docs
            GROUP BY doc_type ORDER BY c DESC
        """)
        by_type = {r["doc_type"]: r["c"] for r in cursor.fetchall()}
        # Tag stats
        cursor.execute("SELECT COUNT(*) as c FROM knowledge_tags")
        tags = cursor.fetchone()["c"]
        return {
            "docs": docs, "chunks": chunks, "tags": tags,
            "by_type": by_type, "fts_available": self._fts_available
        }

    # ========== Tags ==========

    def add_tag(self, chunk_id: int, tag: str) -> dict:
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO knowledge_tags (chunk_id, tag) VALUES (?, ?)",
            (chunk_id, tag.lower().strip()),
        )
        self.db.commit()
        return {"ok": True}

    def list_tags(self, doc_id: int = None) -> list:
        cursor = self.db.cursor()
        if doc_id:
            cursor.execute("""
                SELECT DISTINCT kt.tag FROM knowledge_tags kt
                JOIN knowledge_chunks kc ON kc.id = kt.chunk_id
                WHERE kc.doc_id = ? ORDER BY kt.tag
            """, (doc_id,))
        else:
            cursor.execute("""
                SELECT tag, COUNT(*) as count FROM knowledge_tags
                GROUP BY tag ORDER BY count DESC LIMIT 100
            """)
        return dicts_from_rows(cursor.fetchall())

    def remove_tag(self, chunk_id: int, tag: str) -> bool:
        cursor = self.db.cursor()
        cursor.execute(
            "DELETE FROM knowledge_tags WHERE chunk_id = ? AND tag = ?",
            (chunk_id, tag.lower().strip()),
        )
        self.db.commit()
        return cursor.rowcount > 0

    # ========== Batch Import ==========

    def batch_import(self, file_paths: list) -> dict:
        results = {"success": [], "errors": []}
        for fp in file_paths:
            try:
                r = self.import_document(fp)
                if "error" in r:
                    results["errors"].append({"path": fp, "error": r["error"]})
                else:
                    results["success"].append(r)
            except Exception as e:
                results["errors"].append({"path": fp, "error": str(e)})
        return results

    # ========== Re-index ==========

    def reindex(self, doc_id: int = None) -> dict:
        """Re-index FTS5 for all or specific document."""
        if not self._fts_available:
            return {"reindexed": 0, "error": "FTS5 not available"}
        cursor = self.db.cursor()
        # Clear FTS
        if doc_id:
            cursor.execute("DELETE FROM knowledge_fts WHERE doc_id = ?", (str(doc_id),))
        else:
            cursor.execute("DELETE FROM knowledge_fts")
        # Re-index
        if doc_id:
            cursor.execute(
                "SELECT * FROM knowledge_chunks WHERE doc_id = ? ORDER BY chunk_index",
                (doc_id,),
            )
        else:
            cursor.execute("SELECT * FROM knowledge_chunks ORDER BY doc_id, chunk_index")
        chunks = dicts_from_rows(cursor.fetchall())
        count = 0
        for chunk in chunks:
            try:
                cursor.execute(
                    "INSERT INTO knowledge_fts (content, heading, doc_id) VALUES (?, ?, ?)",
                    (chunk["content"], chunk.get("heading", ""), str(chunk["doc_id"])),
                )
                count += 1
            except Exception:
                pass
        self.db.commit()
        return {"reindexed": count}
