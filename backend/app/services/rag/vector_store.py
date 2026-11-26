
import os

os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_DATASETS_OFFLINE", "1")

import re
import hashlib
import logging
import threading
import time
from functools import lru_cache
from collections import OrderedDict

from pathlib import Path
from collections import defaultdict

import chromadb

from rank_bm25 import BM25Okapi

from sentence_transformers import (
    SentenceTransformer,
    CrossEncoder,
)


# =========================================================
# LOGGING
# =========================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[3]

DB_PATH = BASE_DIR / "knowledge_base" / "chroma_db"

COLLECTION_NAME = "ckd_medical_knowledge"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

EMBEDDING_DEVICE = "cpu"
RERANKER_DEVICE = "cpu"

RETRIEVAL_CANDIDATES = 30
RERANK_TOP_K = 5

# Candidate pool retrieved separately for each facet.
FACET_CANDIDATES = 30

RRF_K = 60


# =========================================================
# TOPIC KEYWORDS
# =========================================================

TOPIC_KEYWORDS = {

    "definition": [
        "ckd definition",
        "definition of ckd",
        "chronic kidney disease definition",
        "what is ckd",
        "what is chronic kidney disease",
        "define ckd",
        "defined",
        "diagnostic criteria",
        "ckd criteria",
        "kidney structure",
        "kidney function abnormalities",
        "three months",
        "kidney damage",
        "cga classification",
    ],

    "evaluation": [
        "egfr",
        "gfr",
        "glomerular filtration rate",
        "albuminuria",
        "uacr",
        "acr",
        "serum creatinine",
        "cystatin c",
        "kidney function assessment",
        "measured gfr",
    ],

    "symptoms": [
        "symptom",
        "symptoms",
        "signs",
        "clinical manifestations",
        "clinical presentation",
        "fatigue",
        "edema",
        "swelling",
        "nausea",
        "reduced appetite",
        "itching",
        "pruritus",
        "muscle cramps",
        "sleep disturbance",
        "uremic symptoms",
    ],

    "risk_factors": [
        "risk factors",
        "diabetes",
        "hypertension",
        "high blood pressure",
        "cardiovascular disease",
        "family history",
        "causes of ckd",
    ],

    "management": [
        "management",
        "treatment",
        "therapy",
        "blood pressure control",
        "lifestyle",
        "diet",
    ],
}


# =========================================================
# QUERY EXPANSIONS
# =========================================================

QUERY_EXPANSIONS = {

    "definition": (
        "KDIGO definition of chronic kidney disease CKD. "
        "Abnormalities of kidney structure or function "
        "present for at least three months with implications "
        "for health. Markers of kidney damage. GFR less than "
        "60 ml/min/1.73 m2. Diagnostic criteria and CGA classification."
    ),

    "symptoms": (
        "Clinical signs symptoms manifestations and clinical "
        "presentation of chronic kidney disease CKD. Fatigue, "
        "edema, swelling, nausea, vomiting, reduced appetite, "
        "poor appetite, pruritus, itching, muscle cramps, "
        "sleep disturbance, urinary changes and uremic manifestations "
        "in advanced kidney disease."
    ),

    "risk_factors": (
        "Chronic kidney disease CKD causes and risk factors. "
        "Diabetes mellitus, hypertension, cardiovascular disease, "
        "family history, genetic factors and nephrotoxic exposure."
    ),

    "management": (
        "KDIGO chronic kidney disease management and treatment. "
        "Blood pressure control, lifestyle interventions, "
        "medication and kidney protective therapy."
    ),
}


# =========================================================
# FACET QUERIES
# =========================================================

FACET_QUERIES = {

    "definition": (
        "KDIGO definition and diagnostic criteria of chronic "
        "kidney disease CKD. Abnormalities of kidney structure "
        "or function present for at least three months with "
        "implications for health. Markers of kidney damage, "
        "GFR less than 60 ml/min/1.73 m2."
    ),

    "uacr": (
        "KDIGO clinical recommendation for urine albumin "
        "measurement and urine albumin to creatinine ratio "
        "ACR UACR. Albuminuria detection, assessment and "
        "monitoring in chronic kidney disease."
    ),

    "serum_creatinine": (
        "KDIGO practice point use serum creatinine SCr and "
        "an estimating equation for initial assessment of "
        "glomerular filtration rate GFR."
    ),

    "gfr": (
        "KDIGO evaluation of glomerular filtration rate GFR "
        "using creatinine based estimated GFR eGFRcr, combined "
        "creatinine cystatin C eGFRcr-cys and measured GFR."
    ),

    "chronicity": (
        "KDIGO proof of chronic kidney disease chronicity. "
        "Minimum duration of three months, historical evidence "
        "and repeat measurements."
    ),

    "symptoms": (
        "Clinical manifestations, signs, symptoms and clinical "
        "presentation of chronic kidney disease CKD. Symptoms "
        "of advanced kidney disease and uremia, fatigue, "
        "edema, nausea, appetite changes, pruritus, itching, "
        "muscle cramps and sleep disturbance."
    ),

    "risk_factors": (
        "Causes and risk factors of chronic kidney disease. "
        "Diabetes, hypertension, cardiovascular disease, "
        "family history, genetic and environmental factors."
    ),

    "management": (
        "KDIGO management and treatment of chronic kidney "
        "disease. Blood pressure control, lifestyle changes, "
        "medication and kidney protective treatment."
    ),
}


# =========================================================
# FACET MATCHING TERMS
# =========================================================

FACET_TERMS = {

    "definition": [
        "chronic kidney disease",
        "kidney structure",
        "kidney function",
        "kidney damage",
        "kidney abnormalities",
        "three months",
        "at least three months",
        "markers of kidney damage",
        "gfr less than 60",
        "less than 60 ml min",
        "cga classification",
        "kidney structure or function",
        "implications for health",
        "diagnostic criteria",
        "persistent abnormalities",
    ],

    "uacr": [
        "urine albumin",
        "urinary albumin",
        "albuminuria",
        "albumin to creatinine ratio",
        "albumin creatinine ratio",
        "uacr",
        "acr",
        "proteinuria",
    ],

    "serum_creatinine": [
        "serum creatinine",
        "serum creat",
        "scr",
        "creatinine measurement",
        "creatinine concentration",
    ],

    "gfr": [
        "glomerular filtration rate",
        "estimated gfr",
        "egfrcr",
        "egfr",
        "measured gfr",
        "gfr category",
    ],

    "chronicity": [
        "chronicity",
        "three months",
        "minimum of 3 months",
        "at least three months",
        "repeat measurements",
        "historical evidence",
        "evidence of chronicity",
    ],

    "symptoms": [
        "symptom",
        "symptoms",
        "sign",
        "signs",
        "fatigue",
        "edema",
        "swelling",
        "nausea",
        "vomiting",
        "clinical manifestations",
        "clinical presentation",
        "reduced appetite",
        "poor appetite",
        "pruritus",
        "itching",
        "muscle cramps",
        "sleep disturbance",
        "urinary symptoms",
        "uremic symptoms",
        "uremia",
        "weakness",
    ],

    "risk_factors": [
        "diabetes",
        "hypertension",
        "cardiovascular disease",
        "family history",
        "risk factors",
        "genetic factors",
        "nephrotoxic",
    ],

    "management": [
        "management",
        "treatment",
        "therapy",
        "blood pressure control",
        "lifestyle",
        "medication",
    ],
}


# =========================================================
# SERVICE CLASS
# =========================================================

class CKDRetrievalService:

    def __init__(self):

        logger.info(
            "Initializing CKD Hybrid Retrieval Service..."
        )

        self.client = None
        self.collection = None

        self.embedding_model = None
        self.reranker = None
        self.bm25 = None

        self.documents = []
        self.document_ids = []
        self.metadatas = []

        self.initialized = False
        self._query_embedding_cache = {}
        self._semantic_cache = OrderedDict()
        self._retrieval_cache = OrderedDict()
        self._retrieval_cache_lock = threading.Lock()
        self._token_cache = {}
        self._document_normalizations = []
        self._document_fingerprints = []
        self._document_quality_penalties = []
        self._id_to_index = {}
        self._quality_penalty_cache = {}
        self._stage_times = {}

        self._initialize()

    # =====================================================
    # INITIALIZATION
    # =====================================================

    def _initialize(self):

        try:

            if not DB_PATH.exists():

                raise FileNotFoundError(
                    f"ChromaDB directory not found: {DB_PATH}"
                )

            logger.info("Connecting to ChromaDB...")

            self.client = chromadb.PersistentClient(
                path=str(DB_PATH)
            )

            self.collection = self.client.get_collection(
                name=COLLECTION_NAME
            )

            count = self.collection.count()

            if count == 0:

                raise ValueError(
                    "CKD knowledge collection is empty."
                )

            logger.info(
                "Collection contains %s documents.",
                count,
            )

            logger.info("Loading embedding model...")

            self.embedding_model = SentenceTransformer(
                EMBEDDING_MODEL,
                device=EMBEDDING_DEVICE,
            )

            logger.info("Loading reranker model...")

            try:

                self.reranker = CrossEncoder(
                    RERANKER_MODEL,
                    device=RERANKER_DEVICE,
                )

                logger.info(
                    "Reranker loaded successfully."
                )

            except Exception as exc:

                logger.warning(
                    "Reranker could not load: %s",
                    exc,
                )

                self.reranker = None

            logger.info("Loading documents for BM25...")

            self._load_documents()

            if not self.documents:

                raise ValueError(
                    "No valid documents found in ChromaDB."
                )

            self._build_bm25()
            self._prepare_document_cache()

            self.initialized = True

            logger.info(
                "CKD Retrieval Service initialized successfully."
            )

            logger.info(
                "Total indexed documents: %s",
                len(self.documents),
            )

        except Exception:

            logger.exception(
                "Failed to initialize CKD Retrieval Service."
            )

            raise

    # =====================================================
    # LOAD DOCUMENTS
    # =====================================================

    def _load_documents(self):

        result = self.collection.get(
            include=[
                "documents",
                "metadatas",
            ]
        )

        documents = result.get("documents") or []
        document_ids = result.get("ids") or []
        metadatas = result.get("metadatas") or []

        valid_documents = []
        valid_ids = []
        valid_metadatas = []

        for index, document in enumerate(documents):

            if not document:
                continue

            document = str(document).strip()

            if not document:
                continue

            valid_documents.append(document)

            valid_ids.append(
                document_ids[index]
                if index < len(document_ids)
                else f"unknown_{index}"
            )

            metadata = (
                metadatas[index]
                if index < len(metadatas)
                else {}
            )

            valid_metadatas.append(
                metadata if isinstance(metadata, dict) else {}
            )

        self.documents = valid_documents
        self.document_ids = valid_ids
        self.metadatas = valid_metadatas

        logger.info(
            "Loaded %s valid documents.",
            len(self.documents),
        )

    def _prepare_document_cache(self):
        start = time.perf_counter()
        self._document_normalizations = [
            self._normalize_text(document)
            for document in self.documents
        ]
        self._document_fingerprints = [
            hashlib.sha256(normalized.encode("utf-8")).hexdigest()
            for normalized in self._document_normalizations
        ]
        self._document_quality_penalties = [
            self._document_quality_penalty(document)
            for document in self.documents
        ]
        self._id_to_index = {
            document_id: index
            for index, document_id in enumerate(self.document_ids)
        }
        logger.info(
            "Prepared document caches for %s chunks in %.1f ms.",
            len(self.documents),
            (time.perf_counter() - start) * 1000,
        )

    # =====================================================
    # TEXT NORMALIZATION
    # =====================================================

    @staticmethod
    @lru_cache(maxsize=4096)
    def _normalize_text(text):

        if not text:
            return ""

        text = str(text).lower()

        text = text.replace("ﬁ", "fi")
        text = text.replace("ﬂ", "fl")

        text = text.replace("–", "-")
        text = text.replace("—", "-")

        text = re.sub(
            r"[^a-z0-9\s\-]",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    # =====================================================
    # PHRASE MATCHING
    # =====================================================

    def _contains_term(self, text, term):

        text = f" {self._normalize_text(text)} "
        term = f" {self._normalize_text(term)} "

        return term in text

    def _contains_any(self, text, terms):

        return any(
            self._contains_term(text, term)
            for term in terms
        )

    # =====================================================
    # TOKENIZATION
    # =====================================================

    def _tokenize(self, text):
        cache_key = self._normalize_text(text)
        if cache_key not in self._token_cache:
            self._token_cache[cache_key] = cache_key.split()
        return self._token_cache[cache_key]

    # =====================================================
    # BM25
    # =====================================================

    def _build_bm25(self):

        logger.info("Building BM25 index...")

        tokenized_documents = [
            self._tokenize(document)
            for document in self.documents
        ]

        self.bm25 = BM25Okapi(
            tokenized_documents
        )

        logger.info(
            "BM25 index ready: %s documents",
            len(tokenized_documents),
        )

    # =====================================================
    # TOPIC DETECTION
    # =====================================================

    def _detect_topic(self, query):

        normalized = self._normalize_text(query)

        scores = {}

        for topic, keywords in TOPIC_KEYWORDS.items():

            scores[topic] = sum(
                1
                for keyword in keywords
                if self._contains_term(normalized, keyword)
            )

        if not scores:
            return None

        best_topic = max(
            scores,
            key=scores.get,
        )

        if scores[best_topic] == 0:
            return None

        return best_topic

    # =====================================================
    # QUERY EXPANSION
    # =====================================================

    def _expand_query(self, query):

        topic = self._detect_topic(query)

        if not topic:
            return query

        if topic == "evaluation":
            return query

        expansion = QUERY_EXPANSIONS.get(
            topic,
            "",
        )

        if not expansion:
            return query

        return f"{query} {expansion}"

    # =====================================================
    # DETECT QUESTION FACETS
    # =====================================================

    def _detect_facets(self, query):

        normalized = self._normalize_text(query)

        facet_detection_terms = {

            "definition": [
                "definition of ckd",
                "define ckd",
                "what is ckd",
                "what is chronic kidney disease",
                "chronic kidney disease definition",
                "ckd criteria",
                "diagnostic criteria",
                "criteria for chronic kidney disease",
                "kidney structure",
                "kidney function abnormalities",
                "what defines chronic kidney disease",
                "definition and criteria",
            ],

            "uacr": [
                "uacr",
                "acr",
                "urine albumin",
                "urinary albumin",
                "albuminuria",
                "albumin to creatinine",
                "albumin creatinine ratio",
                "proteinuria",
            ],

            "serum_creatinine": [
                "serum creatinine",
                "serum creat",
                "blood creatinine",
                "scr",
                "creatinine measurement",
                "creatinine concentration",
            ],

            "gfr": [
                "egfr",
                "gfr",
                "glomerular filtration",
                "estimated filtration rate",
                "measured gfr",
            ],

            "chronicity": [
                "chronicity",
                "three months",
                "3 months",
                "duration",
                "at least three months",
            ],

            "symptoms": [
                "symptom",
                "symptoms",
                "sign",
                "signs",
                "clinical manifestations",
                "clinical presentation",
                "manifestations",
                "fatigue",
                "edema",
                "swelling",
                "nausea",
                "reduced appetite",
                "poor appetite",
                "itching",
                "pruritus",
                "muscle cramps",
                "sleep disturbance",
                "uremic symptoms",
            ],

            "risk_factors": [
                "risk factors",
                "causes",
                "what causes ckd",
            ],

            "management": [
                "management",
                "treatment",
                "therapy",
            ],
        }

        detected = []

        for facet, terms in facet_detection_terms.items():

            if self._contains_any(normalized, terms):
                detected.append(facet)

        return detected

    # =====================================================
    # BUILD SUBQUERIES
    # =====================================================

    def _build_subqueries(self, query):

        normalized = self._normalize_text(query)

        queries = [query]

        # -------------------------------------------------
        # DEFINITION
        # -------------------------------------------------

        if "definition" in self._detect_facets(query):

            queries.extend([

                (
                    "KDIGO definition of chronic kidney disease "
                    "abnormalities of kidney structure or function "
                    "present for at least three months with "
                    "implications for health"
                ),

                (
                    "CKD diagnostic criteria markers of kidney damage "
                    "kidney structure abnormalities kidney function "
                    "abnormalities"
                ),

                (
                    "CKD definition GFR less than 60 ml/min/1.73 m2 "
                    "for at least three months"
                ),

                (
                    "KDIGO CKD classification CGA cause GFR category "
                    "albuminuria category G1 G2 G3 G4 G5 A1 A2 A3"
                ),

                (
                    "markers of kidney damage albuminuria urine sediment "
                    "histological abnormalities imaging abnormalities"
                ),

                (
                    "persistent abnormalities of kidney structure "
                    "or function with implications for health"
                ),

            ])

        # -------------------------------------------------
        # GFR / EGFR
        # -------------------------------------------------

        if self._contains_any(
            normalized,
            [
                "egfr",
                "gfr",
                "glomerular filtration",
                "estimated filtration rate",
                "measured gfr",
            ],
        ):

            queries.extend([

                (
                    "KDIGO estimated glomerular filtration rate "
                    "eGFR evaluation eGFRcr"
                ),

                (
                    "creatinine based estimated GFR eGFRcr "
                    "combined creatinine cystatin C eGFRcr-cys"
                ),

                (
                    "measured GFR mGFR urinary plasma clearance "
                    "exogenous filtration markers"
                ),

                (
                    "KDIGO GFR categories G1 G2 G3a G3b G4 G5"
                ),

            ])

        # -------------------------------------------------
        # SERUM CREATININE
        # -------------------------------------------------

        if self._contains_any(
            normalized,
            [
                "serum creatinine",
                "serum creat",
                "blood creatinine",
                "scr",
                "creatinine measurement",
                "creatinine concentration",
            ],
        ):

            queries.extend([

                (
                    "KDIGO serum creatinine measurement "
                    "blood serum creatinine role in GFR estimation"
                ),

                (
                    "serum creatinine based estimated GFR "
                    "eGFRcr initial assessment kidney function"
                ),

                (
                    "Practice Point use serum creatinine SCr "
                    "and an estimating equation for initial assessment of GFR"
                ),

                (
                    "factors affecting serum creatinine concentration "
                    "creatinine generation dietary intake muscle mass"
                ),

            ])

        # -------------------------------------------------
        # UACR / ACR / ALBUMINURIA
        # -------------------------------------------------

        if "uacr" in self._detect_facets(query):

            queries.extend([

                (
                    "KDIGO urine albumin measurement "
                    "albumin to creatinine ratio ACR UACR "
                    "CKD detection and evaluation"
                ),

                (
                    "urine albumin creatinine ratio UACR "
                    "spot urine sample albumin excretion "
                    "albuminuria assessment"
                ),

                (
                    "KDIGO albuminuria categories A1 A2 A3 "
                    "ACR classification"
                ),

                (
                    "urinary albumin creatinine ratio "
                    "repeat testing elevated ACR "
                    "chronic kidney disease"
                ),

                (
                    "urine albumin measurement and GFR assessment "
                    "together for CKD evaluation"
                ),

                (
                    "measurement of urinary albumin preferred test "
                    "proteinuria detection early detection "
                    "management kidney disease"
                ),

            ])

        # -------------------------------------------------
        # CYSTATIN C
        # -------------------------------------------------

        if self._contains_term(normalized, "cystatin c"):

            queries.extend([

                (
                    "KDIGO cystatin C serum cystatin C "
                    "combined creatinine cystatin C eGFRcr-cys"
                ),

                (
                    "accuracy of creatinine and cystatin C "
                    "combined estimated GFR"
                ),

                (
                    "difference between cystatin C and "
                    "exogenous filtration markers"
                ),

            ])

        # -------------------------------------------------
        # SYMPTOMS
        # -------------------------------------------------

        if "symptoms" in self._detect_facets(query):

            queries.extend([

                (
                    "clinical manifestations and symptoms "
                    "of chronic kidney disease CKD"
                ),

                (
                    "signs and symptoms of chronic kidney disease "
                    "fatigue nausea reduced appetite swelling edema"
                ),

                (
                    "signs and symptoms of advanced chronic kidney disease "
                    "uremia fatigue nausea appetite changes"
                ),

                (
                    "clinical presentation of kidney disease "
                    "urinary symptoms and physical signs"
                ),

                (
                    "advanced CKD manifestations pruritus itching "
                    "muscle cramps sleep disturbance"
                ),

                (
                    "uremic manifestations of advanced kidney disease "
                    "clinical signs and symptoms"
                ),

                (
                    "complications and clinical manifestations "
                    "of advanced chronic kidney disease"
                ),

                (
                    "symptom burden in people with chronic kidney disease "
                    "patient reported symptoms and manifestations"
                ),

            ])

        # -------------------------------------------------
        # RISK FACTORS
        # -------------------------------------------------

        if self._contains_any(
            normalized,
            [
                "risk factors",
                "causes",
                "what causes ckd",
            ],
        ):

            queries.extend([

                (
                    "risk factors and causes of chronic kidney disease "
                    "diabetes hypertension cardiovascular disease"
                ),

                (
                    "CKD risk factors family history genetic disease "
                    "environmental factors nephrotoxic exposure"
                ),

            ])

        # -------------------------------------------------
        # MANAGEMENT
        # -------------------------------------------------

        if self._contains_any(
            normalized,
            [
                "management",
                "treatment",
                "therapy",
            ],
        ):

            queries.append(
                "KDIGO chronic kidney disease management treatment "
                "blood pressure control lifestyle medication"
            )

        # -------------------------------------------------
        # REMOVE DUPLICATES
        # -------------------------------------------------

        unique_queries = []
        seen = set()

        for item in queries:

            normalized_item = self._normalize_text(item)

            if normalized_item not in seen:

                seen.add(normalized_item)
                unique_queries.append(item)
        
        # Keep facet diversity while bounding CPU-heavy repeated searches.
        if len(unique_queries) > 12:
            unique_queries = unique_queries[:12]

        logger.info(
            "Generated %s retrieval subqueries.",
            len(unique_queries),
        )

        return unique_queries

    # =====================================================
    # TOPIC BOOST
    # =====================================================

    def _topic_boost(self, query, document):

        normalized_query = self._normalize_text(query)
        normalized_document = self._normalize_text(document)

        boost = 0.0

        # -------------------------------------------------
        # DEFINITION
        # -------------------------------------------------

        if "definition" in self._detect_facets(query):

            terms = [
                "chronic kidney disease",
                "three months",
                "at least three months",
                "kidney structure",
                "kidney function",
                "kidney damage",
                "kidney abnormalities",
                "markers of kidney damage",
                "gfr less than 60",
                "cga classification",
                "implications for health",
            ]

            boost += sum(
                0.20
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # GFR
        # -------------------------------------------------

        if self._contains_any(
            normalized_query,
            [
                "egfr",
                "gfr",
                "glomerular filtration",
            ],
        ):

            terms = [
                "estimated gfr",
                "egfrcr",
                "glomerular filtration rate",
                "gfr category",
                "measured gfr",
                "egfrcr cys",
            ]

            boost += sum(
                0.20
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # SERUM CREATININE
        # -------------------------------------------------

        if self._contains_any(
            normalized_query,
            [
                "serum creatinine",
                "serum creat",
                "blood creatinine",
                "scr",
                "creatinine measurement",
                "creatinine concentration",
            ],
        ):

            terms = [
                "serum creatinine",
                "creatinine concentration",
                "creatinine measurement",
                "creatinine based",
                "egfrcr",
                "serum creat",
            ]

            boost += sum(
                0.25
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # UACR
        # -------------------------------------------------

        if "uacr" in self._detect_facets(query):

            terms = [
                "urine albumin",
                "urinary albumin",
                "albumin to creatinine ratio",
                "albumin creatinine ratio",
                "albuminuria",
                "uacr",
                "acr",
                "proteinuria",
            ]

            boost += sum(
                0.25
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # CYSTATIN C
        # -------------------------------------------------

        if self._contains_term(
            normalized_query,
            "cystatin c",
        ):

            terms = [
                "cystatin c",
                "egfrcr cys",
                "creatinine and cystatin",
            ]

            boost += sum(
                0.25
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # SYMPTOMS
        # -------------------------------------------------

        if "symptoms" in self._detect_facets(query):

            terms = [
                "symptom",
                "symptoms",
                "fatigue",
                "edema",
                "swelling",
                "nausea",
                "clinical manifestations",
                "clinical presentation",
                "reduced appetite",
                "poor appetite",
                "pruritus",
                "itching",
                "muscle cramps",
                "sleep disturbance",
                "uremia",
                "uremic",
                "vomiting",
                "weakness",
            ]

            boost += sum(
                0.20
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # RISK FACTORS
        # -------------------------------------------------

        if self._contains_any(
            normalized_query,
            [
                "risk factors",
                "causes",
            ],
        ):

            terms = [
                "diabetes",
                "hypertension",
                "cardiovascular disease",
                "family history",
                "risk factors",
            ]

            boost += sum(
                0.20
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        # -------------------------------------------------
        # MANAGEMENT
        # -------------------------------------------------

        if self._contains_any(
            normalized_query,
            [
                "management",
                "treatment",
                "therapy",
            ],
        ):

            terms = [
                "management",
                "treatment",
                "therapy",
                "blood pressure",
                "lifestyle",
            ]

            boost += sum(
                0.20
                for term in terms
                if self._contains_term(normalized_document, term)
            )

        return min(boost, 2.0)

    # =====================================================
    # DOCUMENT QUALITY PENALTY
    # =====================================================

    def _document_quality_penalty(self, document):
        cache_key = hashlib.sha256(
            str(document).encode("utf-8", errors="ignore")
        ).hexdigest()
        if cache_key in self._quality_penalty_cache:
            return self._quality_penalty_cache[cache_key]
        normalized = self._normalize_text(document)
        raw_text = str(document).lower()

        words = normalized.split()

        penalty = 0.0

        # -------------------------------------------------
        # CLEAR LOW-QUALITY SECTION HEADINGS
        # -------------------------------------------------

        heading_patterns = [

            r"(?im)^\s*table of contents\s*$",
            r"(?im)^\s*list of figures\s*$",
            r"(?im)^\s*list of tables\s*$",
            r"(?im)^\s*bibliography\s*$",
            r"(?im)^\s*reference list\s*$",
            r"(?im)^\s*references\s*$",

        ]

        for pattern in heading_patterns:

            if re.search(pattern, raw_text[:600]):
                penalty += 1.0

        # -------------------------------------------------
        # APPENDIX / METHODOLOGY HEADINGS
        # -------------------------------------------------

        methodology_headings = [

            r"(?im)^\s*appendix\s+[a-z0-9]*\s*$",
            r"(?im)^\s*methodology\s*$",
            r"(?im)^\s*statistical analysis\s*$",
            r"(?im)^\s*supplementary material\s*$",

        ]

        for pattern in methodology_headings:

            if re.search(pattern, raw_text[:500]):
                penalty += 0.8

        # -------------------------------------------------
        # FIGURE AND TABLE REFERENCES
        # -------------------------------------------------

        figure_references = re.findall(
            r"\b(?:figure|fig|table)\s+\d+\b",
            normalized,
        )

        if len(words) < 120 and len(figure_references) >= 2:
            penalty += 0.5

        # -------------------------------------------------
        # VERY SHORT CHUNKS
        # -------------------------------------------------

        if len(words) < 15:
            penalty += 0.5

        # -------------------------------------------------
        # REFERENCE INDICATORS
        # -------------------------------------------------

        reference_indicators = [

            r"\bdoi\s*:",
            r"\bdoi\.org/",
            r"\bpmid\s*:",
            r"\bvol(?:ume)?\.?\s*\d+",
            r"\bno\.?\s*\d+",
            r"\bpp\.?\s*\d+",
            r"\bet al\.",
            r"\bjournal of\b",
            r"\bavailable at\b",
            r"\baccessed on\b",

        ]

        reference_hits = sum(
            len(re.findall(pattern, raw_text))
            for pattern in reference_indicators
        )

        year_hits = len(
            re.findall(
                r"\b(?:19|20)\d{2}\b",
                raw_text,
            )
        )

        if (
            len(words) > 30
            and reference_hits >= 4
            and year_hits >= 2
        ):
            penalty += 1.0

        # -------------------------------------------------
        # NUMBERED REFERENCE ENTRIES
        # -------------------------------------------------

        numbered_reference_lines = re.findall(
            r"(?m)^\s*(?:\[\d+\]|\d{1,3}\.)\s+.{10,}",
            str(document),
        )

        if (
            len(numbered_reference_lines) >= 3
            and year_hits >= 2
        ):
            penalty += 1.0

        # -------------------------------------------------
        # REFERENCE-DENSE CHUNKS
        # -------------------------------------------------

        if len(words) > 50:

            citation_density = (
                reference_hits / max(len(words), 1)
            )

            if citation_density > 0.08 and year_hits >= 3:
                penalty += 0.5

        self._quality_penalty_cache[cache_key] = penalty
        return penalty

    # =====================================================
    # RECIPROCAL RANK FUSION
    # =====================================================

    def _reciprocal_rank_fusion(self, ranked_lists):

        fused_scores = defaultdict(float)

        for ranked_list in ranked_lists:

            for rank, document_index in enumerate(
                ranked_list,
                start=1,
            ):

                fused_scores[document_index] += (
                    1.0 / (RRF_K + rank)
                )

        return fused_scores

    # =====================================================
    # CHROMA SEMANTIC SEARCH
    # =====================================================

    def _semantic_search(self, query, top_k):

        if not self.documents:
            return []

        cache_key = (self._normalize_text(query), int(top_k))
        if cache_key in self._semantic_cache:
            ranked_indices = self._semantic_cache.pop(cache_key)
            self._semantic_cache[cache_key] = ranked_indices
            return ranked_indices

        embedding_key = self._normalize_text(query)
        if embedding_key in self._query_embedding_cache:
            embedding = self._query_embedding_cache[embedding_key]
        else:
            embedding = self.embedding_model.encode(
                query,
                normalize_embeddings=True,
            )
            self._query_embedding_cache[embedding_key] = embedding
            if len(self._query_embedding_cache) > 256:
                oldest_key = next(iter(self._query_embedding_cache))
                del self._query_embedding_cache[oldest_key]

        results = self.collection.query(
            query_embeddings=[
                embedding.tolist()
            ],
            n_results=min(
                top_k,
                len(self.documents),
            ),
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

        found_ids = results.get("ids", [[]])[0]

        ranked_indices = []

        for document_id in found_ids:

            if document_id in self._id_to_index:

                ranked_indices.append(
                    self._id_to_index[document_id]
                )

        self._semantic_cache[cache_key] = ranked_indices
        if len(self._semantic_cache) > 128:
            self._semantic_cache.popitem(last=False)

        return ranked_indices

    # =====================================================
    # BM25 KEYWORD SEARCH
    # =====================================================

    def _keyword_search(self, query, top_k):

        tokens = self._tokenize(query)

        scores = self.bm25.get_scores(tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda index: scores[index],
            reverse=True,
        )

        return ranked_indices[:top_k]

    # =====================================================
    # SINGLE QUERY RETRIEVAL
    # =====================================================

    def _retrieve_single_query(
        self,
        query,
        top_k=RETRIEVAL_CANDIDATES,
    ):

        expanded_query = self._expand_query(query)

        semantic_results = self._semantic_search(
            expanded_query,
            top_k,
        )

        keyword_results = self._keyword_search(
            expanded_query,
            top_k,
        )

        fused_scores = self._reciprocal_rank_fusion(
            [
                semantic_results,
                keyword_results,
            ]
        )

        ranked_results = []

        for index, rrf_score in fused_scores.items():

            document = self.documents[index]

            topic_boost = self._topic_boost(
                query,
                document,
            )

            quality_penalty = (
                self._document_quality_penalty(document)
            )

            hybrid_score = (
                rrf_score
                + topic_boost
                - quality_penalty
            )

            ranked_results.append({

                "index": index,

                "hybrid_score": hybrid_score,

                "final_score": hybrid_score,

                "score": hybrid_score,

            })

        ranked_results.sort(
            key=lambda item: item["hybrid_score"],
            reverse=True,
        )

        return ranked_results

    # =====================================================
    # CROSS ENCODER RERANKING
    # =====================================================

    def _rerank_documents(
        self,
        query,
        candidates,
    ):

        if not candidates:
            return []

        if self.reranker is None:

            logger.warning(
                "Reranker unavailable. Using hybrid ranking."
            )

            return candidates

        candidates = candidates[:30]

        pairs = []

        for candidate in candidates:

            document = self.documents[
                candidate["index"]
            ]

            pairs.append([
                query,
                document,
            ])

        try:

            scores = self.reranker.predict(
                pairs,
                show_progress_bar=False,
            )

            reranked = []

            for candidate, rerank_score in zip(
                candidates,
                scores,
            ):

                index = candidate["index"]

                document = self.documents[index]

                topic_boost = self._topic_boost(
                    query,
                    document,
                )

                quality_penalty = (
                    self._document_quality_penalty(document)
                )

                hybrid_score = candidate.get(
                    "best_hybrid_score",
                    candidate.get("hybrid_score", 0.0),
                )

                matched_queries = candidate.get(
                    "matched_queries",
                    0,
                )

                # Small consensus bonus when a document
                # appears in multiple independent subqueries.
                consensus_bonus = min(
                    matched_queries * 0.03,
                    0.15,
                )

                final_score = (
                    float(rerank_score)
                    + (0.15 * hybrid_score)
                    + (0.20 * topic_boost)
                    + consensus_bonus
                    - (0.50 * quality_penalty)
                )

                updated = candidate.copy()

                updated.update({

                    "rerank_score": float(rerank_score),

                    "final_score": final_score,

                    "score": final_score,

                    "hybrid_score": hybrid_score,

                })

                reranked.append(updated)

            reranked.sort(
                key=lambda item: item["final_score"],
                reverse=True,
            )

            return reranked

        except Exception:

            logger.exception(
                "Reranking failed. Using hybrid results."
            )

            return candidates

    # =====================================================
    # MERGE CANDIDATES
    # =====================================================

    def _merge_candidates(
        self,
        original_candidates,
        new_candidates,
    ):

        merged = {}

        for candidate in original_candidates:

            index = candidate["index"]

            merged[index] = candidate.copy()

        for candidate in new_candidates:

            index = candidate["index"]

            if index not in merged:

                merged[index] = candidate.copy()

            else:

                existing = merged[index]

                existing_score = existing.get(
                    "hybrid_score",
                    0.0,
                )

                new_score = candidate.get(
                    "hybrid_score",
                    0.0,
                )

                if new_score > existing_score:

                    existing["best_hybrid_score"] = new_score

                    existing["hybrid_score"] = new_score

                else:

                    existing["best_hybrid_score"] = max(
                        existing.get(
                            "best_hybrid_score",
                            existing_score,
                        ),
                        new_score,
                    )

        return list(merged.values())

    # =====================================================
    # FACET-AWARE DOCUMENT SELECTION
    # =====================================================

    def _select_facet_aware(
        self,
        query,
        candidates,
        top_k,
    ):

        if not candidates:
            return []

        facets = self._detect_facets(query)

        if not facets:
            return candidates[:top_k]

        logger.info(
            "Detected question facets: %s",
            facets,
        )

        selected = []
        selected_indices = set()

        # -------------------------------------------------
        # SEARCH EACH FACET INDEPENDENTLY
        # -------------------------------------------------

        for facet in facets:

            if len(selected) >= top_k:
                break

            facet_query = FACET_QUERIES.get(facet)

            facet_terms = FACET_TERMS.get(
                facet,
                [],
            )

            if not facet_query or not facet_terms:
                continue

            logger.info(
                "Performing independent retrieval for facet: %s",
                facet,
            )

            # This is the main improvement:
            # Search ChromaDB and BM25 again using the
            # specific facet query instead of relying
            # only on the original candidate pool.

            facet_candidates = self._retrieve_single_query(
                facet_query,
                FACET_CANDIDATES,
            )

            # Merge independent facet results with
            # the original multi-query candidates.

            combined_candidates = self._merge_candidates(
                candidates,
                facet_candidates,
            )

            eligible = []

            for candidate in combined_candidates:

                index = candidate["index"]

                if index in selected_indices:
                    continue

                document = self.documents[index]

                if self._contains_any(
                    document,
                    facet_terms,
                ):

                    eligible.append(candidate)

            eligible = eligible[:20]

            if not eligible:

                logger.warning(
                    "No matching evidence found for facet: %s",
                    facet,
                )

                continue

            # -------------------------------------------------
            # FACET-SPECIFIC CROSS ENCODER RERANKING
            # -------------------------------------------------

            if self.reranker is not None:

                pairs = [
                    [
                        facet_query,
                        self.documents[item["index"]],
                    ]
                    for item in eligible
                ]

                try:

                    scores = self.reranker.predict(
                        pairs,
                        show_progress_bar=False,
                    )

                    facet_ranked = []

                    for candidate, score in zip(
                        eligible,
                        scores,
                    ):

                        index = candidate["index"]

                        document = self.documents[index]

                        topic_boost = self._topic_boost(
                            facet_query,
                            document,
                        )

                        quality_penalty = (
                            self._document_quality_penalty(
                                document
                            )
                        )

                        facet_score = (
                            float(score)
                            + (0.20 * topic_boost)
                            - (0.50 * quality_penalty)
                        )

                        updated = candidate.copy()

                        updated["facet_score"] = facet_score

                        facet_ranked.append(updated)

                    facet_ranked.sort(
                        key=lambda item: item["facet_score"],
                        reverse=True,
                    )

                except Exception:

                    logger.exception(
                        "Facet reranking failed for %s",
                        facet,
                    )

                    facet_ranked = sorted(
                        eligible,
                        key=lambda item: item.get(
                            "final_score",
                            item.get("hybrid_score", 0.0),
                        ),
                        reverse=True,
                    )

            else:

                facet_ranked = sorted(
                    eligible,
                    key=lambda item: item.get(
                        "final_score",
                        item.get("hybrid_score", 0.0),
                    ),
                    reverse=True,
                )

            # -------------------------------------------------
            # SELECT BEST DOCUMENT FOR THIS FACET
            # -------------------------------------------------

            if facet_ranked:

                best = facet_ranked[0]

                index = best["index"]

                selected.append(best)

                selected_indices.add(index)

                logger.info(
                    "Facet %s selected document: %s | Score: %.4f",
                    facet,
                    self.document_ids[index],
                    best.get(
                        "facet_score",
                        best.get("final_score", 0.0),
                    ),
                )

        # -------------------------------------------------
        # FILL REMAINING SLOTS
        # -------------------------------------------------

        # Merge the original candidate pool with all
        # independently retrieved facet candidates.

        combined_candidates = self._merge_candidates(
            candidates,
            [
                item
                for item in selected
            ],
        )

        remaining = [
            item
            for item in combined_candidates
            if item["index"] not in selected_indices
        ]

        remaining.sort(
            key=lambda item: item.get(
                "final_score",
                item.get(
                    "hybrid_score",
                    0.0,
                ),
            ),
            reverse=True,
        )

        for candidate in remaining:

            if len(selected) >= top_k:
                break

            index = candidate["index"]

            if index in selected_indices:
                continue

            selected.append(candidate)

            selected_indices.add(index)

        logger.info(
            "Facet-aware selection returned %s documents.",
            len(selected),
        )

        return selected[:top_k]

    # =====================================================
    # DEDUPLICATION
    # =====================================================

    def _deduplicate_documents(self, candidates):

        seen = set()

        unique_candidates = []

        for candidate in candidates:

            index = candidate["index"]

            fingerprint = (
                self._document_fingerprints[index]
                if index < len(self._document_fingerprints)
                else hashlib.sha256(
                    self._normalize_text(self.documents[index]).encode("utf-8")
                ).hexdigest()
            )

            if fingerprint in seen:
                continue

            seen.add(fingerprint)

            unique_candidates.append(candidate)

        return unique_candidates

    # =====================================================
    # FORMAT RESULT
    # =====================================================

    def _format_result(self, candidate):

        index = candidate["index"]

        document = self.documents[index]

        metadata = self.metadatas[index]

        document_id = self.document_ids[index]

        final_score = candidate.get(
            "final_score",
            candidate.get("hybrid_score", 0.0),
        )

        hybrid_score = candidate.get(
            "hybrid_score",
            final_score,
        )

        return {

            "id": document_id,

            "content": document,

            "document": document,

            "page_content": document,

            "metadata": metadata,

            "score": float(final_score),

            "final_score": float(final_score),

            "hybrid_score": float(hybrid_score),

            "rerank_score": candidate.get(
                "rerank_score",
                None,
            ),

            "facet_score": candidate.get(
                "facet_score",
                None,
            ),

        }

    # =====================================================
    # MAIN RETRIEVAL FUNCTION
    # =====================================================

    def retrieve_documents(
        self,
        query,
        top_k=RERANK_TOP_K,
        **kwargs,
    ):

        if not self.initialized:

            raise RuntimeError(
                "Retrieval service is not initialized."
            )

        if not query or not str(query).strip():
            return []

        query = str(query).strip()

        top_k = max(
            1,
            int(top_k),
        )

        cache_key = (
            self._normalize_text(query),
            int(top_k),
        )
        with self._retrieval_cache_lock:
            if cache_key in self._retrieval_cache:
                cached = self._retrieval_cache.pop(cache_key)
                self._retrieval_cache[cache_key] = cached
                logger.info(
                    "Returning cached retrieval for normalized query "
                    "(%s evidence chunks).",
                    len(cached),
                )
                return [
                    {
                        **item,
                        "metadata": dict(item.get("metadata") or {}),
                    }
                    for item in cached
                ]

        single_query = kwargs.get(
            "_single_query",
            False,
        )

        logger.info(
            "Retrieving evidence for: %s",
            query,
        )

        # -------------------------------------------------
        # SINGLE QUERY MODE
        # -------------------------------------------------

        if single_query:

            candidates = self._retrieve_single_query(
                query,
                RETRIEVAL_CANDIDATES,
            )

            candidates = self._deduplicate_documents(
                candidates
            )

            reranked = self._rerank_documents(
                query,
                candidates,
            )

            selected = reranked[:top_k]

            formatted = [
                self._format_result(item)
                for item in selected
            ]
            with self._retrieval_cache_lock:
                self._retrieval_cache[cache_key] = formatted
                if len(self._retrieval_cache) > 64:
                    self._retrieval_cache.popitem(last=False)
            return [
                {
                    **item,
                    "metadata": dict(item.get("metadata") or {}),
                }
                for item in formatted
            ]

        # -------------------------------------------------
        # MULTI QUERY MODE
        # -------------------------------------------------

        subqueries = self._build_subqueries(query)

        logger.info(
            "Generated %s retrieval subqueries.",
            len(subqueries),
        )

        all_candidates = {}

        for subquery in subqueries:

            results = self._retrieve_single_query(
                subquery,
                RETRIEVAL_CANDIDATES,
            )

            for rank, candidate in enumerate(
                results,
                start=1,
            ):

                index = candidate["index"]

                if index not in all_candidates:

                    all_candidates[index] = candidate.copy()

                    all_candidates[index][
                        "multi_query_score"
                    ] = 0.0

                    all_candidates[index][
                        "matched_queries"
                    ] = 0

                    all_candidates[index][
                        "best_hybrid_score"
                    ] = candidate.get(
                        "hybrid_score",
                        0.0,
                    )

                # Accumulate reciprocal rank contribution.

                all_candidates[index][
                    "multi_query_score"
                ] += 1.0 / (RRF_K + rank)

                all_candidates[index][
                    "matched_queries"
                ] += 1

                # Preserve the strongest hybrid score.

                all_candidates[index][
                    "best_hybrid_score"
                ] = max(
                    all_candidates[index]["best_hybrid_score"],
                    candidate.get("hybrid_score", 0.0),
                )

        candidates = list(
            all_candidates.values()
        )

        candidates = self._deduplicate_documents(
            candidates
        )

        # -------------------------------------------------
        # MULTI-QUERY RANKING
        # -------------------------------------------------

        for candidate in candidates:

            candidate["hybrid_score"] = candidate.get(
                "best_hybrid_score",
                candidate.get("hybrid_score", 0.0),
            )

        candidates.sort(
            key=lambda item: (
                item["multi_query_score"],
                item["matched_queries"],
                item["best_hybrid_score"],
            ),
            reverse=True,
        )

        # Keep a bounded candidate pool.

        candidates = candidates[
            :RETRIEVAL_CANDIDATES * 2
        ]

        # -------------------------------------------------
        # RERANK AGAINST ORIGINAL QUESTION
        # -------------------------------------------------

        reranked = self._rerank_documents(
            query,
            candidates,
        )

        # -------------------------------------------------
        # FACET-AWARE FINAL SELECTION
        # -------------------------------------------------

        selected = self._select_facet_aware(
            query=query,
            candidates=reranked,
            top_k=top_k,
        )

        formatted_results = [
            self._format_result(item)
            for item in selected
        ]

        logger.info(
            "Retrieved %s evidence chunks.",
            len(formatted_results),
        )

        for position, item in enumerate(
            formatted_results,
            start=1,
        ):

            logger.info(
                "Result %s | ID: %s | Score: %.4f",
                position,
                item["id"],
                item["final_score"],
            )
        
        with self._retrieval_cache_lock:
            self._retrieval_cache[cache_key] = formatted_results
            if len(self._retrieval_cache) > 64:
                self._retrieval_cache.popitem(last=False)

        return [
            {
                **item,
                "metadata": dict(item.get("metadata") or {}),
            }
            for item in formatted_results
        ]

    # =====================================================
    # SEARCH ALIAS
    # =====================================================

    def search(
        self,
        query,
        top_k=RERANK_TOP_K,
    ):

        return self.retrieve_documents(
            query=query,
            top_k=top_k,
        )


# =========================================================
# GLOBAL RETRIEVAL SERVICE
# =========================================================

retrieval_service = CKDRetrievalService()
