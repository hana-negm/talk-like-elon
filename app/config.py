# Deployment settings. The training notebook reads these three values too, so the model is trained and served
# with exactly the same system prompt. Change them HERE (and only here).

# Hugging Face model repository that holds the quantized model (must be public).
# Replace YOUR_HF_USERNAME with the real Hugging Face username before the final run.
HF_REPO_ID = "hana-negm/talk-like-elon-3b-gguf"

# Name of the GGUF file inside that repository (the notebook renames the export to this).
GGUF_FILENAME = "talk-like-elon-3b.Q4_K_M.gguf"

# System prompt used for BOTH fine-tuning and serving. Do not edit after training, or retrain.
SYSTEM_PROMPT = ("You are an AI that imitates how Elon Musk speaks in interviews. "
                 "Answer the interviewer's question in the first person, in his direct, conversational style.")
