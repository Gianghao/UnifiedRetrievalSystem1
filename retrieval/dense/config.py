MODEL_ID = "BAAI/bge-m3"
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"

# The 4 dense models for the 3-8 Dec sweep. Revisions pinned 2 Dec 2026.
# e5 models were trained with these prefixes; without them their scores drop silently.
MODELS = {
    "bge-m3": {
        "id": "BAAI/bge-m3",
        "revision": "5617a9f61b028005a4858fdac845db406aefb181",
        "query_prefix": "", "passage_prefix": "",
    },
    "e5-large": {
        "id": "intfloat/multilingual-e5-large",
        "revision": "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3",
        "query_prefix": "query: ", "passage_prefix": "passage: ",
    },
    "e5-small": {
        "id": "intfloat/multilingual-e5-small",
        "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        "query_prefix": "query: ", "passage_prefix": "passage: ",
    },
    # BGE-M3 fine-tuned on ~300k Vietnamese triplets (picked from VN-MTEB). No prefix, no word segmentation.
    "vi-embedding": {
        "id": "AITeamVN/Vietnamese_Embedding",
        "revision": "dea33aa1ab339f38d66ae0a40e6c40e0a9249568",
        "query_prefix": "", "passage_prefix": "",
    },
}
