"""
KOSMOS V9 World Model
=====================

Persistent state management for the biomarker discovery pipeline.

Manages 6 JSON state files:
- state.json: Execution state, checkpoints
- entities.json: All biological entities
- hypotheses.json: Scientific hypotheses
- findings.json: Accumulated findings
- questions.json: Open research questions
- agents.json: Agent status

Provides context management between blocks.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict


@dataclass
class MemoryAnchors:
    """Always-loaded context anchors."""
    disease_definition: str = ""
    disease_type: str = ""
    affected_tissues: List[str] = field(default_factory=list)
    top_20_candidates: List[Dict] = field(default_factory=list)
    critical_findings: List[str] = field(default_factory=list)
    quality_gate_status: Dict[str, str] = field(default_factory=dict)


@dataclass
class PipelineState:
    """Current pipeline execution state."""
    disease: str = ""
    version: str = "V9.0"
    current_block: str = "A"
    current_phase: str = "A1"
    phases_completed: List[str] = field(default_factory=list)
    quality_gates_passed: int = 0
    quality_gates_warned: int = 0
    quality_gates_failed: int = 0
    errors: List[str] = field(default_factory=list)
    start_time: str = ""
    last_update: str = ""
    end_time: str = ""
    memory_anchors: MemoryAnchors = field(default_factory=MemoryAnchors)


class KosmosV9WorldModel:
    """
    KOSMOS V9 World Model for persistent state management.

    Usage:
        model = KosmosV9WorldModel("/path/to/run")
        model.initialize("Parkinson Disease")

        # During execution
        model.advance_phase("A2")
        model.add_entity({"type": "gene", "id": "SNCA"})
        model.add_finding("High SNCA expression in substantia nigra")

        # Context management
        context = model.get_block_context("B")
        model.save_block_summary("A", "Block A discovered 150 genes...")
    """

    STATE_FILES = [
        "state.json",
        "entities.json",
        "hypotheses.json",
        "findings.json",
        "questions.json",
        "agents.json"
    ]

    INITIAL_HYPOTHESES = [
        {
            "id": "H1",
            "statement": "Disease-associated pathways contain dysregulated metabolites detectable in blood",
            "status": "testing",
            "evidence": []
        },
        {
            "id": "H2",
            "statement": "Sensor nodes in metabolic network are optimal biomarker candidates",
            "status": "testing",
            "evidence": []
        },
        {
            "id": "H3",
            "statement": "Causal metabolites have higher clinical utility than effect markers",
            "status": "testing",
            "evidence": []
        },
        {
            "id": "H4",
            "statement": "Multi-tissue metabolic modeling reveals tissue-blood exchange biomarkers",
            "status": "testing",
            "evidence": []
        },
        {
            "id": "H5",
            "statement": "Seven-factor scoring integrates multi-modal evidence optimally",
            "status": "testing",
            "evidence": []
        }
    ]

    INITIAL_QUESTIONS = [
        {"id": "Q1", "question": "Which metabolic pathways are most dysregulated?", "status": "open"},
        {"id": "Q2", "question": "What metabolites have highest observability scores?", "status": "open"},
        {"id": "Q3", "question": "Which candidates are causally linked to disease?", "status": "open"},
        {"id": "Q4", "question": "What is the optimal diagnostic panel size?", "status": "open"},
        {"id": "Q5", "question": "Which biomarkers are specific to this disease?", "status": "open"}
    ]

    AGENTS = {
        "PATHFINDER": {"status": "idle", "current_task": None},
        "FLUX": {"status": "idle", "current_task": None},
        "SENSOR": {"status": "idle", "current_task": None},
        "CAUSAL": {"status": "idle", "current_task": None},
        "LITERATURE": {"status": "idle", "current_task": None},
        "TRANSPORT": {"status": "idle", "current_task": None},
        "STRUCTURE": {"status": "idle", "current_task": None},
        "VALIDATE": {"status": "idle", "current_task": None},
        "INTEGRATE": {"status": "idle", "current_task": None},
        "ML": {"status": "idle", "current_task": None}
    }

    def __init__(self, workspace_dir: str):
        """
        Initialize the world model.

        Args:
            workspace_dir: Path to run workspace directory
        """
        self.workspace_dir = Path(workspace_dir)
        self.kosmos_dir = self.workspace_dir / "kosmos"
        self.summaries_dir = self.kosmos_dir / "context_summaries"

        self.state = PipelineState()
        self.entities: Dict[str, Dict] = {}
        self.hypotheses: List[Dict] = []
        self.findings: List[Dict] = []
        self.questions: List[Dict] = []
        self.agents: Dict[str, Dict] = {}

    def initialize(self, disease_name: str) -> None:
        """
        Initialize the world model for a new run.

        Args:
            disease_name: Name of the disease to analyze
        """
        # Create directories
        self.kosmos_dir.mkdir(parents=True, exist_ok=True)
        self.summaries_dir.mkdir(parents=True, exist_ok=True)

        # Create block directories
        for block in ["a", "b", "c", "d", "e", "f", "g", "h"]:
            (self.workspace_dir / f"block_{block}").mkdir(exist_ok=True)

        # Initialize state
        now = datetime.now().isoformat()
        self.state = PipelineState(
            disease=disease_name,
            version="V9.0",
            current_block="A",
            current_phase="A1",
            start_time=now,
            last_update=now,
            memory_anchors=MemoryAnchors(
                disease_definition=disease_name
            )
        )

        # Initialize other state
        self.entities = {}
        self.hypotheses = self.INITIAL_HYPOTHESES.copy()
        self.findings = []
        self.questions = self.INITIAL_QUESTIONS.copy()
        self.agents = {k: v.copy() for k, v in self.AGENTS.items()}

        # Save all state files
        self._save_all()

    def load(self) -> bool:
        """
        Load existing world model state.

        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            # Load state
            state_path = self.kosmos_dir / "state.json"
            if state_path.exists():
                with open(state_path, 'r') as f:
                    data = json.load(f)
                    self.state = PipelineState(
                        disease=data.get("disease", ""),
                        version=data.get("version", "V9.0"),
                        current_block=data.get("current_block", "A"),
                        current_phase=data.get("current_phase", "A1"),
                        phases_completed=data.get("phases_completed", []),
                        quality_gates_passed=data.get("quality_gates_passed", 0),
                        quality_gates_warned=data.get("quality_gates_warned", 0),
                        errors=data.get("errors", []),
                        start_time=data.get("start_time", ""),
                        last_update=data.get("last_update", ""),
                        memory_anchors=MemoryAnchors(**data.get("memory_anchors", {}))
                    )

            # Load other files
            self.entities = self._load_json("entities.json", {})
            self.hypotheses = self._load_json("hypotheses.json", [])
            self.findings = self._load_json("findings.json", [])
            self.questions = self._load_json("questions.json", [])
            self.agents = self._load_json("agents.json", self.AGENTS.copy())

            return True

        except Exception as e:
            print(f"Error loading world model: {e}")
            return False

    def _load_json(self, filename: str, default: Any) -> Any:
        """Load JSON file or return default."""
        path = self.kosmos_dir / filename
        if path.exists():
            with open(path, 'r') as f:
                return json.load(f)
        return default

    def _save_all(self) -> None:
        """Save all state files."""
        self._save_state()
        self._save_json("entities.json", self.entities)
        self._save_json("hypotheses.json", self.hypotheses)
        self._save_json("findings.json", self.findings)
        self._save_json("questions.json", self.questions)
        self._save_json("agents.json", self.agents)

    def _save_state(self) -> None:
        """Save state.json."""
        self.state.last_update = datetime.now().isoformat()
        state_dict = asdict(self.state)
        self._save_json("state.json", state_dict)

    def _save_json(self, filename: str, data: Any) -> None:
        """Save data to JSON file."""
        path = self.kosmos_dir / filename
        with open(path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

    # =========================================================================
    # PHASE MANAGEMENT
    # =========================================================================

    def advance_phase(self, next_phase: str, block: Optional[str] = None) -> None:
        """
        Advance to next phase.

        Args:
            next_phase: Phase ID (e.g., "A2", "B1")
            block: Block ID (optional, derived from phase)
        """
        # Mark current phase as complete
        if self.state.current_phase not in self.state.phases_completed:
            self.state.phases_completed.append(self.state.current_phase)

        # Update current phase
        self.state.current_phase = next_phase
        self.state.current_block = block or next_phase[0]

        self._save_state()

    def complete_block(self, block: str) -> None:
        """
        Mark a block as complete.

        Args:
            block: Block ID (A-H)
        """
        # Mark all phases in block as complete
        block_phases = self._get_block_phases(block)
        for phase in block_phases:
            if phase not in self.state.phases_completed:
                self.state.phases_completed.append(phase)

        # Advance to next block if not finished
        next_block = chr(ord(block) + 1)
        if next_block <= 'H':
            self.state.current_block = next_block
            self.state.current_phase = f"{next_block}1"
        else:
            self.state.current_block = "COMPLETE"
            self.state.current_phase = "FINISHED"
            self.state.end_time = datetime.now().isoformat()

        self._save_state()

    def _get_block_phases(self, block: str) -> List[str]:
        """Get phases for a block."""
        phases_per_block = {
            "A": ["A1", "A2", "A3"],
            "B": ["B1", "B2", "B3", "B4", "B5", "B6"],
            "C": ["C1", "C2", "C3"],
            "D": ["D1", "D2", "D3"],
            "E": ["E1", "E2", "E3"],
            "F": ["F1", "F2", "F3"],
            "G": ["G1", "G2", "G3", "G4"],
            "H": ["H1", "H2", "H3"]
        }
        return phases_per_block.get(block, [])

    # =========================================================================
    # QUALITY GATES
    # =========================================================================

    def record_quality_gate(self, phase: str, status: str,
                           criterion: str, value: Any) -> None:
        """
        Record quality gate result.

        Args:
            phase: Phase ID
            status: "PASSED", "WARNING", or "FAILED"
            criterion: Quality criterion description
            value: Actual value
        """
        if status == "PASSED":
            self.state.quality_gates_passed += 1
        elif status == "WARNING":
            self.state.quality_gates_warned += 1
        else:
            self.state.quality_gates_failed += 1

        self.state.memory_anchors.quality_gate_status[phase] = status

        # Add finding
        self.add_finding(
            f"Quality gate {phase}: {status} ({criterion} = {value})",
            confidence=1.0 if status == "PASSED" else 0.5
        )

        self._save_state()

    # =========================================================================
    # ENTITIES
    # =========================================================================

    def add_entity(self, entity: Dict) -> str:
        """
        Add a biological entity.

        Args:
            entity: Entity dictionary with type, id, name, etc.

        Returns:
            Entity ID
        """
        entity_id = f"{entity.get('type', 'unknown')}:{entity.get('id', '')}"
        self.entities[entity_id] = {
            **entity,
            "added_phase": self.state.current_phase,
            "added_time": datetime.now().isoformat()
        }
        self._save_json("entities.json", self.entities)
        return entity_id

    def get_entities_by_type(self, entity_type: str) -> List[Dict]:
        """Get all entities of a specific type."""
        return [e for e in self.entities.values() if e.get("type") == entity_type]

    # =========================================================================
    # FINDINGS
    # =========================================================================

    def add_finding(self, finding: str, confidence: float = 0.5,
                   evidence: Optional[List[str]] = None) -> None:
        """
        Add a finding.

        Args:
            finding: Finding statement
            confidence: Confidence level (0-1)
            evidence: Supporting evidence
        """
        self.findings.append({
            "id": f"F{len(self.findings) + 1}",
            "finding": finding,
            "confidence": confidence,
            "evidence": evidence or [],
            "phase": self.state.current_phase,
            "timestamp": datetime.now().isoformat()
        })
        self._save_json("findings.json", self.findings)

        # Update critical findings if high confidence
        if confidence >= 0.8:
            self.state.memory_anchors.critical_findings.append(finding)
            self._save_state()

    # =========================================================================
    # MEMORY ANCHORS
    # =========================================================================

    def update_memory_anchors(self, updates: Dict[str, Any]) -> None:
        """
        Update memory anchors.

        Args:
            updates: Dictionary of anchor updates
        """
        for key, value in updates.items():
            if hasattr(self.state.memory_anchors, key):
                setattr(self.state.memory_anchors, key, value)
        self._save_state()

    def update_top_candidates(self, candidates: List[Dict]) -> None:
        """
        Update top 20 biomarker candidates.

        Args:
            candidates: List of candidate dictionaries
        """
        self.state.memory_anchors.top_20_candidates = candidates[:20]
        self._save_state()

    # =========================================================================
    # CONTEXT MANAGEMENT
    # =========================================================================

    def get_block_context(self, block: str) -> Dict[str, Any]:
        """
        Get context for starting a new block.

        Args:
            block: Block ID (A-H)

        Returns:
            Dictionary with context for the block
        """
        context = {
            "state": asdict(self.state),
            "memory_anchors": asdict(self.state.memory_anchors),
            "current_block": block
        }

        # Load previous block summary if exists
        prev_block = chr(ord(block) - 1) if block > 'A' else None
        if prev_block:
            summary_path = self.summaries_dir / f"block_{prev_block.lower()}_summary.md"
            if summary_path.exists():
                context["previous_summary"] = summary_path.read_text()

        # Include relevant entities
        context["entity_count"] = len(self.entities)
        context["finding_count"] = len(self.findings)

        return context

    def save_block_summary(self, block: str, summary: str) -> None:
        """
        Save block summary for context management.

        Args:
            block: Block ID
            summary: Summary text (max 2000 tokens recommended)
        """
        summary_path = self.summaries_dir / f"block_{block.lower()}_summary.md"
        summary_path.write_text(summary)

    # =========================================================================
    # AGENTS
    # =========================================================================

    def update_agent(self, agent: str, status: str, task: Optional[str] = None) -> None:
        """
        Update agent status.

        Args:
            agent: Agent name
            status: "idle", "working", "completed", "error"
            task: Current task description
        """
        if agent in self.agents:
            self.agents[agent] = {
                "status": status,
                "current_task": task,
                "last_update": datetime.now().isoformat()
            }
            self._save_json("agents.json", self.agents)

    # =========================================================================
    # SUMMARY
    # =========================================================================

    def get_summary(self) -> Dict[str, Any]:
        """Get current world model summary."""
        return {
            "disease": self.state.disease,
            "version": self.state.version,
            "current_block": self.state.current_block,
            "current_phase": self.state.current_phase,
            "phases_completed": len(self.state.phases_completed),
            "total_entities": len(self.entities),
            "total_findings": len(self.findings),
            "quality_gates": {
                "passed": self.state.quality_gates_passed,
                "warned": self.state.quality_gates_warned,
                "failed": self.state.quality_gates_failed
            },
            "top_candidates": len(self.state.memory_anchors.top_20_candidates),
            "start_time": self.state.start_time,
            "last_update": self.state.last_update
        }
