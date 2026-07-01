"""Memory System — Episodic + Semantic (A-MEM Zettelkasten + Evolution) + Procedural"""
import json
import time
import re
from typing import Optional, List, Dict, Any
from ..database import now, dict_from_row, dicts_from_rows


class MemorySystem:
    """Three-layer memory with A-MEM Zettelkasten enhancement and memory evolution."""

    def __init__(self, db_conn):
        self.db = db_conn

    # ========== Episodic Memory ==========

    def add_episodic(self, summary: str, details: str = "", importance: float = 0.5,
                     tags: list = None, event_time: float = None) -> dict:
        cursor = self.db.cursor()
        t = event_time or time.time()
        tags_json = json.dumps(tags or [])
        cursor.execute(
            "INSERT INTO episodic_memory (event_time, summary, details, importance, tags, created_at, accessed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (t, summary, details, importance, tags_json, t, t),
        )
        self.db.commit()
        mem_id = cursor.lastrowid

        # Auto-link to related semantic memories
        linked = self.auto_cross_link(mem_id, summary, details, tags or [])

        return {"id": mem_id, "summary": summary, "importance": importance, "cross_links_created": linked}

    def update_episodic(self, mem_id: int, summary: str = None, details: str = None,
                        importance: float = None, tags: list = None) -> bool:
        cursor = self.db.cursor()
        updates = []
        params = []
        if summary is not None:
            updates.append("summary = ?")
            params.append(summary)
        if details is not None:
            updates.append("details = ?")
            params.append(details)
        if importance is not None:
            updates.append("importance = ?")
            params.append(importance)
        if tags is not None:
            updates.append("tags = ?")
            params.append(json.dumps(tags))
        if not updates:
            return False
        updates.append("accessed_at = ?")
        params.append(time.time())
        params.append(mem_id)
        cursor.execute(
            f"UPDATE episodic_memory SET {', '.join(updates)} WHERE id = ?",
            params,
        )
        self.db.commit()
        return cursor.rowcount > 0

    def search_episodic(self, query: str, limit: int = 20) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM episodic_memory WHERE summary LIKE ? OR details LIKE ? "
            "ORDER BY importance DESC, created_at DESC LIMIT ?",
            (f"%{query}%", f"%{query}%", limit),
        )
        return dicts_from_rows(cursor.fetchall())

    def list_episodic(self, limit: int = 50, offset: int = 0, days: int = None,
                      min_importance: float = None) -> list:
        cursor = self.db.cursor()
        conditions = []
        params = []
        if days:
            cutoff = time.time() - days * 86400
            conditions.append("event_time >= ?")
            params.append(cutoff)
        if min_importance is not None:
            conditions.append("importance >= ?")
            params.append(min_importance)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        cursor.execute(
            f"SELECT * FROM episodic_memory {where} ORDER BY event_time DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        )
        return dicts_from_rows(cursor.fetchall())

    def delete_episodic(self, mem_id: int) -> bool:
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM episodic_memory WHERE id = ?", (mem_id,))
        self.db.commit()
        return cursor.rowcount > 0

    # ========== Semantic Memory (A-MEM Zettelkasten + Evolution) ==========

    def add_semantic(self, key: str, value: str, category: str = "general",
                     confidence: float = 1.0, source_type: str = None,
                     source_id: str = None) -> dict:
        cursor = self.db.cursor()
        t = time.time()

        # Check if key already exists
        cursor.execute("SELECT id, value, confidence FROM semantic_memory WHERE key = ?", (key,))
        existing = cursor.fetchone()

        if existing:
            mem_id = existing["id"]
            old_value = existing["value"]
            old_confidence = existing["confidence"]

            # A-MEM Evolution: merge new info into existing memory
            merged_value = self._merge_values(old_value, value)
            new_confidence = max(confidence, old_confidence)

            cursor.execute("""
                UPDATE semantic_memory SET value = ?, confidence = ?, updated_at = ?
                WHERE id = ?
            """, (merged_value, new_confidence, t, mem_id))
            self.db.commit()

            # Log evolution
            self._log_evolution(mem_id, "semantic", "value", old_value, merged_value,
                                f"evolved via add_semantic: new confidence={new_confidence}")

            # Auto-link with related memories
            self._auto_link(mem_id, key, merged_value, category)
            return {"id": mem_id, "key": key, "evolved": True}

        # New memory
        cursor.execute("""
            INSERT INTO semantic_memory (key, value, category, confidence, source_type, source_id, access_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
        """, (key, value, category, confidence, source_type, source_id, t, t))
        self.db.commit()
        mem_id = cursor.lastrowid

        # A-MEM: Auto-link with existing related memories
        self._auto_link(mem_id, key, value, category)

        # A-MEM Evolution: update existing related memories with new context
        self._update_related_memories(mem_id, key, value, category)

        return {"id": mem_id, "key": key, "evolved": False}

    def _merge_values(self, old_value: str, new_value: str) -> str:
        """Merge two values, keeping both pieces of information."""
        if old_value == new_value:
            return old_value
        # If new value is significantly longer, it might be an update
        if len(new_value) > len(old_value) * 1.5:
            return new_value
        # If they share significant overlap, keep the more detailed one
        old_words = set(old_value.lower().split())
        new_words = set(new_value.lower().split())
        overlap = len(old_words & new_words)
        if overlap > 0.5 * min(len(old_words), len(new_words)):
            return old_value if len(old_value) >= len(new_value) else new_value
        # Otherwise combine
        return f"{old_value} | {new_value}"

    def _get_semantic_id(self, key: str) -> Optional[int]:
        cursor = self.db.cursor()
        cursor.execute("SELECT id FROM semantic_memory WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["id"] if row else None

    def _auto_link(self, mem_id: int, key: str, value: str, category: str):
        """A-MEM Zettelkasten: Auto-link new memory with existing related memories."""
        cursor = self.db.cursor()
        keywords = set(key.lower().split() + value.lower().split()[:20])
        cursor.execute(
            "SELECT id, key, value FROM semantic_memory WHERE id != ? AND (key LIKE ? OR value LIKE ?) LIMIT 15",
            (mem_id, f"%{key[:20]}%", f"%{key[:20]}%"),
        )
        related = dicts_from_rows(cursor.fetchall())
        for rel in related:
            cursor.execute(
                "SELECT id FROM semantic_links WHERE from_id = ? AND to_id = ?",
                (mem_id, rel["id"]),
            )
            if not cursor.fetchone():
                rel_keywords = set(rel["key"].lower().split() + rel["value"].lower().split()[:20])
                overlap = len(keywords & rel_keywords)
                weight = min(1.0, overlap / max(len(keywords), 1))
                if weight > 0.1:
                    cursor.execute(
                        "INSERT INTO semantic_links (from_id, to_id, relation, weight) VALUES (?, ?, 'related', ?)",
                        (mem_id, rel["id"], weight),
                    )
        self.db.commit()

    def _update_related_memories(self, mem_id: int, key: str, value: str, category: str):
        """A-MEM Evolution: When new memory is added, update existing related memories
        with new context to create a dynamic knowledge network."""
        cursor = self.db.cursor()

        # Find strongly related memories (weight > 0.3)
        cursor.execute("""
            SELECT sm.id, sm.key, sm.value, sl.weight
            FROM semantic_links sl
            JOIN semantic_memory sm ON sl.to_id = sm.id
            WHERE sl.from_id = ? AND sl.weight > 0.3
            ORDER BY sl.weight DESC
            LIMIT 5
        """, (mem_id,))
        related = dicts_from_rows(cursor.fetchall())

        for rel in related:
            # Update related memory's value to include cross-reference
            new_value = rel["value"]
            if key not in new_value and value[:50] not in new_value:
                # Add a brief cross-reference
                ref = f"[related: {key}]"
                if ref not in new_value:
                    new_value = f"{new_value} {ref}"
                    cursor.execute(
                        "UPDATE semantic_memory SET value = ?, updated_at = ? WHERE id = ?",
                        (new_value, time.time(), rel["id"]),
                    )

        self.db.commit()

    def update_semantic(self, mem_id: int, key: str = None, value: str = None,
                        category: str = None, confidence: float = None) -> bool:
        cursor = self.db.cursor()
        updates = []
        params = []
        if key is not None:
            updates.append("key = ?")
            params.append(key)
        if value is not None:
            updates.append("value = ?")
            params.append(value)
        if category is not None:
            updates.append("category = ?")
            params.append(category)
        if confidence is not None:
            updates.append("confidence = ?")
            params.append(confidence)
        if not updates:
            return False
        updates.append("updated_at = ?")
        params.append(time.time())
        params.append(mem_id)
        cursor.execute(
            f"UPDATE semantic_memory SET {', '.join(updates)} WHERE id = ?",
            params,
        )
        self.db.commit()
        return cursor.rowcount > 0

    def search_semantic(self, query: str, limit: int = 20) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM semantic_memory WHERE key LIKE ? OR value LIKE ? OR category LIKE ? "
            "ORDER BY confidence DESC, access_count DESC LIMIT ?",
            (f"%{query}%", f"%{query}%", f"%{query}%", limit),
        )
        results = dicts_from_rows(cursor.fetchall())
        for r in results:
            cursor.execute("UPDATE semantic_memory SET access_count = access_count + 1 WHERE id = ?", (r["id"],))
        self.db.commit()
        return results

    def get_semantic_links(self, mem_id: int) -> list:
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT sl.*, sm.key as target_key, sm.value as target_value
            FROM semantic_links sl
            JOIN semantic_memory sm ON sl.to_id = sm.id
            WHERE sl.from_id = ?
            ORDER BY sl.weight DESC
        """, (mem_id,))
        return dicts_from_rows(cursor.fetchall())

    def get_all_links(self, limit: int = 100) -> list:
        """Get all semantic links for network visualization."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT sl.*, sm1.key as source_key, sm2.key as target_key
            FROM semantic_links sl
            JOIN semantic_memory sm1 ON sl.from_id = sm1.id
            JOIN semantic_memory sm2 ON sl.to_id = sm2.id
            ORDER BY sl.weight DESC
            LIMIT ?
        """, (limit,))
        return dicts_from_rows(cursor.fetchall())

    def list_semantic(self, limit: int = 50, offset: int = 0, category: str = None) -> list:
        cursor = self.db.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM semantic_memory WHERE category = ? ORDER BY confidence DESC, access_count DESC LIMIT ? OFFSET ?",
                (category, limit, offset),
            )
        else:
            cursor.execute(
                "SELECT * FROM semantic_memory ORDER BY confidence DESC, access_count DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        return dicts_from_rows(cursor.fetchall())

    def delete_semantic(self, mem_id: int) -> bool:
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM semantic_links WHERE from_id = ? OR to_id = ?", (mem_id, mem_id))
        cursor.execute("DELETE FROM semantic_memory WHERE id = ?", (mem_id,))
        self.db.commit()
        return cursor.rowcount > 0

    # ========== Similarity Detection + Auto-Merge ==========

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using keyword overlap."""
        words1 = set(re.findall(r'\w+', text1.lower()))
        words2 = set(re.findall(r'\w+', text2.lower()))
        if not words1 or not words2:
            return 0.0
        intersection = words1 & words2
        union = words1 | words2
        return len(intersection) / max(len(union), 1)

    def find_similar_memories(self, threshold: float = 0.85) -> list:
        """Find pairs of similar semantic memories for potential merging."""
        cursor = self.db.cursor()
        cursor.execute("SELECT id, key, value, category FROM semantic_memory ORDER BY id")
        all_memories = dicts_from_rows(cursor.fetchall())

        pairs = []
        for i in range(len(all_memories)):
            for j in range(i + 1, len(all_memories)):
                sim = self._calculate_similarity(
                    f"{all_memories[i]['key']} {all_memories[i]['value']}",
                    f"{all_memories[j]['key']} {all_memories[j]['value']}",
                )
                if sim >= threshold:
                    pairs.append({
                        "source": all_memories[i],
                        "target": all_memories[j],
                        "similarity": sim,
                    })
        return pairs

    def merge_memories(self, keep_id: int, merge_id: int) -> dict:
        """Merge two semantic memories into one."""
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM semantic_memory WHERE id = ?", (keep_id,))
        keep = dict_from_row(cursor.fetchone())
        cursor.execute("SELECT * FROM semantic_memory WHERE id = ?", (merge_id,))
        merge = dict_from_row(cursor.fetchone())

        if not keep or not merge:
            return {"error": "Memory not found"}

        # Merge values
        merged_value = self._merge_values(keep["value"], merge["value"])
        merged_confidence = max(keep["confidence"], merge["confidence"])

        cursor.execute(
            "UPDATE semantic_memory SET value = ?, confidence = ?, updated_at = ? WHERE id = ?",
            (merged_value, merged_confidence, time.time(), keep_id),
        )

        # Log evolution
        self._log_evolution(keep_id, "semantic", "value", keep["value"], merged_value,
                            f"merged from memory #{merge_id}: {merge['key']}")
        self._log_evolution(merge_id, "semantic", "merged_into", merge["value"], f"merged into #{keep_id}",
                            f"memory #{merge_id} merged into #{keep_id}")

        # Move all links from merge to keep
        cursor.execute(
            "UPDATE semantic_links SET from_id = ? WHERE from_id = ? AND to_id != ?",
            (keep_id, merge_id, keep_id),
        )
        cursor.execute(
            "UPDATE semantic_links SET to_id = ? WHERE to_id = ? AND from_id != ?",
            (keep_id, merge_id, keep_id),
        )

        # Delete duplicate links
        cursor.execute("""
            DELETE FROM semantic_links WHERE id IN (
                SELECT sl1.id FROM semantic_links sl1
                JOIN semantic_links sl2 ON sl1.from_id = sl2.from_id AND sl1.to_id = sl2.to_id
                WHERE sl1.id > sl2.id
            )
        """)

        # Delete merged memory
        cursor.execute("DELETE FROM semantic_links WHERE from_id = ? OR to_id = ?", (merge_id, merge_id))
        cursor.execute("DELETE FROM semantic_memory WHERE id = ?", (merge_id,))
        self.db.commit()

        return {"merged": True, "keep_id": keep_id, "removed_id": merge_id}

    # ========== Procedural Memory ==========

    def add_procedural(self, name: str, description: str, steps: list,
                       category: str = "general") -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO procedural_memory (name, description, steps, category, success_count, fail_count, avg_duration_ms, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 0, 0, 0, ?, ?)",
            (name, description, json.dumps(steps), category, t, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "name": name}

    def search_procedural(self, query: str, limit: int = 20) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM procedural_memory WHERE name LIKE ? OR description LIKE ? OR category LIKE ? "
            "ORDER BY success_count DESC LIMIT ?",
            (f"%{query}%", f"%{query}%", f"%{query}%", limit),
        )
        return dicts_from_rows(cursor.fetchall())

    def record_procedural_result(self, proc_id: int, success: bool, duration_ms: float = 0):
        cursor = self.db.cursor()
        if success:
            cursor.execute(
                "UPDATE procedural_memory SET success_count = success_count + 1, "
                "avg_duration_ms = (avg_duration_ms + ?) / 2, updated_at = ? WHERE id = ?",
                (duration_ms, time.time(), proc_id),
            )
        else:
            cursor.execute(
                "UPDATE procedural_memory SET fail_count = fail_count + 1, updated_at = ? WHERE id = ?",
                (time.time(), proc_id),
            )
        self.db.commit()

    # ========== Message Extraction Engine ==========

    def extract_from_message(self, role: str, content: str, conversation_id: int = None) -> dict:
        """Extract key facts from a chat message and create memories."""
        extracted = {"episodic": None, "semantic": [], "importance": 0.0}

        # Only extract from assistant responses with substantive content
        if role != "assistant" or len(content) < 50:
            return extracted

        # Calculate importance based on content characteristics
        importance = 0.3  # base
        if len(content) > 200:
            importance += 0.1
        if any(kw in content.lower() for kw in ["记住", "重要", "关键", "核心", "总结"]):
            importance += 0.2
        if any(kw in content.lower() for kw in ["我是", "我喜欢", "我不喜欢", "我的名字"]):
            importance += 0.3

        # Create episodic memory for significant exchanges
        if importance >= 0.4:
            summary = content[:100] + ("..." if len(content) > 100 else "")
            tags = self._extract_tags(content)
            ep = self.add_episodic(
                summary=summary,
                details=content[:500],
                importance=min(importance, 1.0),
                tags=tags,
            )
            extracted["episodic"] = ep

        # Extract key facts for semantic memory
        facts = self._extract_key_facts(content)
        for fact in facts:
            sem = self.add_semantic(
                key=fact["key"],
                value=fact["value"],
                category="extracted",
                confidence=fact.get("confidence", 0.5),
                source_type="chat",
                source_id=str(conversation_id) if conversation_id else None,
            )
            extracted["semantic"].append(sem)

        extracted["importance"] = importance
        return extracted

    def _extract_tags(self, content: str) -> list:
        """Extract tags from content."""
        tags = set()
        # Extract #hashtags
        hashtags = re.findall(r'#(\w+)', content)
        tags.update(hashtags)
        # Extract key technical terms
        tech_terms = ["AI", "Agent", "API", "Python", "JavaScript", "SQL", "LLM", "MCP",
                      "GPT", "DeepSeek", "Ollama", "Electron", "React", "FastAPI"]
        for term in tech_terms:
            if term.lower() in content.lower():
                tags.add(term.lower())
        return list(tags)[:10]

    def _extract_key_facts(self, content: str) -> list:
        """Extract key facts from content for semantic memory."""
        facts = []
        sentences = re.split(r'[。！？\n]', content)

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 10:
                continue

            # Look for definition patterns
            def_match = re.match(r'^(.{2,20})(是|是指|指的是|是一种|是一个)(.{5,})', sentence)
            if def_match:
                facts.append({
                    "key": f"定义_{def_match.group(1).strip()}",
                    "value": sentence[:200],
                    "confidence": 0.7,
                })
                continue

            # Look for important statements
            if any(kw in sentence for kw in ["记住", "重要", "关键", "核心", "注意"]):
                facts.append({
                    "key": f"重要_{sentence[:20]}",
                    "value": sentence[:200],
                    "confidence": 0.8,
                })
                continue

            # Look for factual statements (contains numbers or technical terms)
            if re.search(r'\d+', sentence) and len(sentence) > 20:
                facts.append({
                    "key": f"事实_{sentence[:20]}",
                    "value": sentence[:200],
                    "confidence": 0.5,
                })

        return facts[:5]  # Limit to 5 facts per message

    # ========== Memory Consolidation ==========

    def consolidate(self) -> dict:
        """Extract important episodic memories into semantic memory."""
        cursor = self.db.cursor()
        t = time.time()
        cutoff = t - 86400 * 7  # Last 7 days

        cursor.execute(
            "SELECT * FROM episodic_memory WHERE importance >= 0.7 AND event_time >= ? ORDER BY importance DESC LIMIT 20",
            (cutoff,),
        )
        important_events = dicts_from_rows(cursor.fetchall())

        consolidated = 0
        for event in important_events:
            key = f"event_{event['id']}"
            value = event["summary"]
            if event["details"]:
                value += f" | {event['details']}"
            self.add_semantic(
                key=key,
                value=value,
                category="consolidated",
                confidence=event["importance"],
                source_type="episodic",
                source_id=str(event["id"]),
            )
            consolidated += 1

        # Archive old low-importance episodic memories (>30 days)
        old_cutoff = t - 86400 * 30
        cursor.execute(
            "UPDATE episodic_memory SET details = NULL WHERE importance < 0.3 AND event_time < ?",
            (old_cutoff,),
        )
        archived = cursor.rowcount
        self.db.commit()

        # Auto-merge similar memories
        merged = 0
        similar_pairs = self.find_similar_memories(0.85)
        for pair in similar_pairs:
            self.merge_memories(pair["source"]["id"], pair["target"]["id"])
            merged += 1

        return {"consolidated": consolidated, "archived": archived, "merged": merged}

    def create_link(self, source_id: int, source_type: str, target_id: int,
                    target_type: str, relation_type: str = "related") -> dict:
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO semantic_links (from_id, to_id, relation) VALUES (?, ?, ?)",
            (source_id, target_id, relation_type),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "relation": relation_type}

    # ========== 1. 重要性衰减 + 遗忘曲线 ==========

    def apply_decay(self, half_life_days: float = 30.0) -> dict:
        """Apply importance decay to episodic memories not recently accessed.
        Uses exponential decay: importance *= 0.5^(days_since_access / half_life)"""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "SELECT id, importance, accessed_at FROM episodic_memory WHERE accessed_at IS NOT NULL"
        )
        memories = dicts_from_rows(cursor.fetchall())
        decayed = 0
        for m in memories:
            days_since = (t - m["accessed_at"]) / 86400
            if days_since > 1:
                decay_factor = 0.5 ** (days_since / half_life_days)
                new_importance = m["importance"] * decay_factor
                if new_importance < 0.05:
                    # Archive very low importance memories
                    cursor.execute(
                        "UPDATE episodic_memory SET details = NULL, importance = ? WHERE id = ?",
                        (0.05, m["id"]),
                    )
                else:
                    cursor.execute(
                        "UPDATE episodic_memory SET importance = ? WHERE id = ?",
                        (round(new_importance, 4), m["id"]),
                    )
                decayed += 1
        self.db.commit()
        return {"decayed": decayed}

    def boost_importance(self, mem_id: int, boost: float = 0.1) -> bool:
        """Boost importance of a memory (e.g., when recalled)."""
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE episodic_memory SET importance = MIN(1.0, importance + ?), accessed_at = ? WHERE id = ?",
            (boost, time.time(), mem_id),
        )
        self.db.commit()
        return cursor.rowcount > 0

    def get_forgotten_memories(self, threshold: float = 0.2, limit: int = 20) -> list:
        """Get memories below importance threshold that need review."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM episodic_memory WHERE importance < ? ORDER BY importance ASC LIMIT ?",
            (threshold, limit),
        )
        return dicts_from_rows(cursor.fetchall())

    # ========== 2. 跨类型链接（情景↔语义） ==========

    def create_cross_link(self, episodic_id: int, semantic_id: int,
                          relation: str = "related", weight: float = 1.0) -> dict:
        """Link an episodic memory to a semantic memory."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "SELECT id FROM cross_type_links WHERE episodic_id = ? AND semantic_id = ?",
            (episodic_id, semantic_id),
        )
        if cursor.fetchone():
            return {"error": "Link already exists"}
        cursor.execute(
            "INSERT INTO cross_type_links (episodic_id, semantic_id, relation, weight, created_at) VALUES (?, ?, ?, ?, ?)",
            (episodic_id, semantic_id, relation, weight, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "relation": relation}

    def get_cross_links_for_episodic(self, episodic_id: int) -> list:
        """Get all semantic memories linked to an episodic memory."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT cl.*, sm.key, sm.value, sm.category, sm.confidence
            FROM cross_type_links cl
            JOIN semantic_memory sm ON cl.semantic_id = sm.id
            WHERE cl.episodic_id = ?
            ORDER BY cl.weight DESC
        """, (episodic_id,))
        return dicts_from_rows(cursor.fetchall())

    def get_cross_links_for_semantic(self, semantic_id: int) -> list:
        """Get all episodic memories linked to a semantic memory."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT cl.*, em.summary, em.importance, em.event_time
            FROM cross_type_links cl
            JOIN episodic_memory em ON cl.episodic_id = em.id
            WHERE cl.semantic_id = ?
            ORDER BY cl.weight DESC
        """, (semantic_id,))
        return dicts_from_rows(cursor.fetchall())

    def get_all_cross_links(self, limit: int = 100) -> list:
        """Get all cross-type links for graph visualization."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT cl.*, em.summary as episodic_summary, sm.key as semantic_key
            FROM cross_type_links cl
            JOIN episodic_memory em ON cl.episodic_id = em.id
            JOIN semantic_memory sm ON cl.semantic_id = sm.id
            ORDER BY cl.weight DESC
            LIMIT ?
        """, (limit,))
        return dicts_from_rows(cursor.fetchall())

    def auto_cross_link(self, episodic_id: int, summary: str, details: str, tags: list) -> int:
        """Auto-link an episodic memory to related semantic memories."""
        cursor = self.db.cursor()
        keywords = set(re.findall(r'\w+', (summary + " " + (details or "")).lower()))
        cursor.execute(
            "SELECT id, key, value FROM semantic_memory ORDER BY confidence DESC LIMIT 50"
        )
        all_semantic = dicts_from_rows(cursor.fetchall())
        linked = 0
        for sem in all_semantic:
            sem_words = set(re.findall(r'\w+', (sem["key"] + " " + sem["value"]).lower()))
            overlap = len(keywords & sem_words)
            if overlap > 2:
                weight = min(1.0, overlap / max(len(keywords), 1) * 2)
                cursor.execute(
                    "SELECT id FROM cross_type_links WHERE episodic_id = ? AND semantic_id = ?",
                    (episodic_id, sem["id"]),
                )
                if not cursor.fetchone():
                    cursor.execute(
                        "INSERT INTO cross_type_links (episodic_id, semantic_id, relation, weight, created_at) VALUES (?, ?, 'related', ?, ?)",
                        (episodic_id, sem["id"], weight, time.time()),
                    )
                    linked += 1
        self.db.commit()
        return linked

    # ========== 3. 记忆进化追踪（版本历史） ==========

    def _log_evolution(self, memory_id: int, memory_type: str, field: str,
                       old_value: str, new_value: str, reason: str = ""):
        """Log a memory evolution event."""
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO memory_evolution_log (memory_id, memory_type, field, old_value, new_value, reason, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (memory_id, memory_type, field, str(old_value)[:500], str(new_value)[:500], reason, time.time()),
        )
        self.db.commit()

    def get_evolution_history(self, memory_id: int, memory_type: str = None, limit: int = 50) -> list:
        """Get evolution history for a specific memory."""
        cursor = self.db.cursor()
        if memory_type:
            cursor.execute(
                "SELECT * FROM memory_evolution_log WHERE memory_id = ? AND memory_type = ? ORDER BY created_at DESC LIMIT ?",
                (memory_id, memory_type, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM memory_evolution_log WHERE memory_id = ? ORDER BY created_at DESC LIMIT ?",
                (memory_id, limit),
            )
        return dicts_from_rows(cursor.fetchall())

    def get_recent_evolution(self, limit: int = 20) -> list:
        """Get recent evolution events across all memories."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM memory_evolution_log ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return dicts_from_rows(cursor.fetchall())

    # ========== 4. 记忆复习（间隔重复 - SM-2 算法） ==========

    def _sm2_next_review(self, quality: int, interval_days: float, ease_factor: float,
                         review_count: int) -> tuple:
        """SM-2 spaced repetition algorithm.
        quality: 0-5 (0=complete blackout, 5=perfect recall)
        Returns (new_interval, new_ease_factor, new_review_count)"""
        if quality < 3:
            # Failed recall — reset interval
            new_interval = 1.0
            new_review_count = 0
        else:
            if review_count == 0:
                new_interval = 1.0
            elif review_count == 1:
                new_interval = 6.0
            else:
                new_interval = interval_days * ease_factor
            new_review_count = review_count + 1

        new_ease = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        new_ease = max(1.3, new_ease)  # Minimum ease factor

        return (new_interval, new_ease, new_review_count)

    def schedule_review(self, memory_id: int, memory_type: str) -> dict:
        """Schedule a memory for review (initial schedule)."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "SELECT id FROM memory_reviews WHERE memory_id = ? AND memory_type = ?",
            (memory_id, memory_type),
        )
        if cursor.fetchone():
            return {"error": "Already scheduled"}
        cursor.execute(
            "INSERT INTO memory_reviews (memory_id, memory_type, interval_days, ease_factor, next_review_at, review_count, created_at) "
            "VALUES (?, ?, 1.0, 2.5, ?, 0, ?)",
            (memory_id, memory_type, t + 86400, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "next_review_at": t + 86400}

    def perform_review(self, memory_id: int, memory_type: str, quality: int) -> dict:
        """Perform a spaced repetition review.
        quality: 0-5 (0=forgot completely, 5=perfect recall)"""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM memory_reviews WHERE memory_id = ? AND memory_type = ?",
            (memory_id, memory_type),
        )
        review = dict_from_row(cursor.fetchone())
        t = time.time()

        if not review:
            # Auto-schedule if not yet scheduled
            self.schedule_review(memory_id, memory_type)
            cursor.execute(
                "SELECT * FROM memory_reviews WHERE memory_id = ? AND memory_type = ?",
                (memory_id, memory_type),
            )
            review = dict_from_row(cursor.fetchone())

        new_interval, new_ease, new_count = self._sm2_next_review(
            quality, review["interval_days"], review["ease_factor"], review["review_count"]
        )
        next_review = t + new_interval * 86400

        cursor.execute(
            "UPDATE memory_reviews SET interval_days = ?, ease_factor = ?, next_review_at = ?, "
            "last_reviewed_at = ?, review_count = ? WHERE id = ?",
            (new_interval, new_ease, next_review, t, new_count, review["id"]),
        )

        # Boost importance on successful recall
        if quality >= 3 and memory_type == "episodic":
            self.boost_importance(memory_id, 0.05 * quality)

        self.db.commit()
        return {
            "id": review["id"],
            "interval_days": new_interval,
            "ease_factor": new_ease,
            "next_review_at": next_review,
            "review_count": new_count,
            "quality": quality,
        }

    def get_due_reviews(self, limit: int = 20) -> list:
        """Get memories due for review."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "SELECT * FROM memory_reviews WHERE next_review_at <= ? ORDER BY next_review_at ASC LIMIT ?",
            (t, limit),
        )
        due = dicts_from_rows(cursor.fetchall())
        # Enrich with actual memory content
        enriched = []
        for d in due:
            if d["memory_type"] == "episodic":
                cursor.execute(
                    "SELECT summary, importance FROM episodic_memory WHERE id = ?",
                    (d["memory_id"],),
                )
            elif d["memory_type"] == "semantic":
                cursor.execute(
                    "SELECT key, value, confidence FROM semantic_memory WHERE id = ?",
                    (d["memory_id"],),
                )
            else:
                cursor.execute(
                    "SELECT name, description FROM procedural_memory WHERE id = ?",
                    (d["memory_id"],),
                )
            mem = dict_from_row(cursor.fetchone())
            if mem:
                d["content"] = mem
                enriched.append(d)
        return enriched

    def get_review_stats(self) -> dict:
        """Get review statistics."""
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM memory_reviews")
        total = cursor.fetchone()["c"]
        cursor.execute(
            "SELECT COUNT(*) as c FROM memory_reviews WHERE next_review_at <= ?",
            (time.time(),),
        )
        due = cursor.fetchone()["c"]
        cursor.execute("SELECT AVG(ease_factor) as avg FROM memory_reviews")
        avg_ease = cursor.fetchone()["avg"] or 0
        return {"total_scheduled": total, "due_now": due, "avg_ease_factor": round(avg_ease, 2)}

    # ========== 5. 记忆冲突检测 ==========

    def detect_conflicts(self, new_key: str, new_value: str, threshold: float = 0.6) -> list:
        """Detect if new semantic memory conflicts with existing ones."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT id, key, value, category FROM semantic_memory WHERE category = ? OR key LIKE ?",
            ("general", f"%{new_key[:15]}%"),
        )
        existing = dicts_from_rows(cursor.fetchall())
        conflicts = []

        for mem in existing:
            # Check for direct contradiction
            if self._is_contradiction(new_value, mem["value"]):
                conflicts.append({
                    "existing_id": mem["id"],
                    "existing_key": mem["key"],
                    "existing_value": mem["value"],
                    "new_value": new_value,
                    "field": "value",
                    "severity": 0.8,
                })
            # Check for value mismatch on same key
            elif mem["key"].lower() == new_key.lower() and mem["value"] != new_value:
                sim = self._calculate_similarity(mem["value"], new_value)
                if sim < threshold:
                    conflicts.append({
                        "existing_id": mem["id"],
                        "existing_key": mem["key"],
                        "existing_value": mem["value"],
                        "new_value": new_value,
                        "field": "value",
                        "severity": round(1.0 - sim, 2),
                    })

        return conflicts

    def _is_contradiction(self, text_a: str, text_b: str) -> bool:
        """Check if two texts contradict each other."""
        # Simple contradiction detection via negation markers
        negation_markers = ["不是", "没有", "不能", "不会", "不可以", "not ", "never ", "cannot ", "don't "]
        a_lower = text_a.lower()
        b_lower = text_b.lower()

        # Check if one text negates the other
        for marker in negation_markers:
            if marker in a_lower:
                # Extract the core claim after negation
                parts = a_lower.split(marker, 1)
                if len(parts) > 1 and parts[1].strip()[:30] in b_lower:
                    return True
            if marker in b_lower:
                parts = b_lower.split(marker, 1)
                if len(parts) > 1 and parts[1].strip()[:30] in a_lower:
                    return True
        return False

    def save_conflict(self, conflict: dict) -> dict:
        """Save a detected conflict to the database."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO memory_conflicts (memory_id_a, memory_id_b, type_a, type_b, field, "
            "value_a, value_b, severity, created_at) VALUES (?, ?, 'semantic', 'semantic', ?, ?, ?, ?, ?)",
            (conflict["existing_id"], 0, conflict["field"],
             conflict["existing_value"], conflict["new_value"],
             conflict["severity"], t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "severity": conflict["severity"]}

    def resolve_conflict(self, conflict_id: int, resolution: str, keep_id: int = None) -> dict:
        """Resolve a memory conflict."""
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE memory_conflicts SET resolved = 1, resolution = ? WHERE id = ?",
            (resolution, conflict_id),
        )
        self.db.commit()
        return {"resolved": True, "conflict_id": conflict_id}

    def get_conflicts(self, unresolved_only: bool = True, limit: int = 20) -> list:
        """Get memory conflicts."""
        cursor = self.db.cursor()
        if unresolved_only:
            cursor.execute(
                "SELECT * FROM memory_conflicts WHERE resolved = 0 ORDER BY severity DESC LIMIT ?",
                (limit,),
            )
        else:
            cursor.execute(
                "SELECT * FROM memory_conflicts ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        return dicts_from_rows(cursor.fetchall())

    # ========== Graph ==========

    def get_memory_graph(self) -> dict:
        cursor = self.db.cursor()
        # Nodes: episodic memories
        cursor.execute("SELECT id, summary, importance, event_time, 'episodic' as type FROM episodic_memory")
        episodic_nodes = dicts_from_rows(cursor.fetchall())
        # Nodes: semantic memories
        cursor.execute("SELECT id, key as summary, confidence as importance, created_at as event_time, 'semantic' as type FROM semantic_memory")
        semantic_nodes = dicts_from_rows(cursor.fetchall())
        # Edges: semantic_links
        cursor.execute("""
            SELECT sl.id, sl.from_id as source_id, sl.to_id as target_id, sl.relation as relation_type, 'semantic_link' as type
            FROM semantic_links sl
        """)
        semantic_edges = dicts_from_rows(cursor.fetchall())
        # Edges: cross_type_links
        cursor.execute("""
            SELECT ctl.id, ctl.episodic_id as source_id, ctl.semantic_id as target_id,
                   ctl.relation as relation_type, 'cross_type' as type, ctl.weight
            FROM cross_type_links ctl
        """)
        cross_edges = dicts_from_rows(cursor.fetchall())
        return {
            "nodes": episodic_nodes + semantic_nodes,
            "edges": semantic_edges + cross_edges,
        }

    # ========== Stats (Enhanced) ==========

    def get_stats(self) -> dict:
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory")
        episodic_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory")
        semantic_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM procedural_memory")
        procedural_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_links")
        links_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM cross_type_links")
        cross_links = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM memory_evolution_log")
        evolution_events = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM memory_conflicts WHERE resolved = 0")
        unresolved_conflicts = cursor.fetchone()["c"]
        return {
            "episodic": episodic_count,
            "semantic": semantic_count,
            "procedural": procedural_count,
            "links": links_count,
            "cross_type_links": cross_links,
            "evolution_events": evolution_events,
            "unresolved_conflicts": unresolved_conflicts,
        }
