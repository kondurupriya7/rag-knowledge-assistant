"""
Milestone 1, step 3: turn extracted document text into overlapping chunks.

Why overlap? When you split text into fixed-size pieces, an answer can end up
split across a chunk boundary. A small overlap (e.g. 150 of 1000 characters)
means the sentence right before/after a cut is duplicated in both chunks, so
retrieval in Milestone 2 is less likely to miss it.

This is intentionally dependency-free — pure Python string handling — so you
can unit test it without spinning up FastAPI.
"""

from dataclasses import dataclass


@dataclass
class Chunk:
    index: int
    text: str
    char_count: int


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list[Chunk]:
    """
    Split `text` into overlapping chunks of roughly `chunk_size` characters.

    Strategy: walk the text in windows of `chunk_size`, but instead of cutting
    at an arbitrary character, back up to the nearest paragraph break ("\n\n"),
    then sentence break (". "), so chunks don't end mid-sentence when avoidable.
    """
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    text = text.strip()
    if not text:
        return []

    chunks: list[Chunk] = []
    start = 0
    text_len = len(text)
    index = 0

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # If we're not at the very end of the text, try to end on a clean
        # boundary rather than mid-word/mid-sentence.
        if end < text_len:
            paragraph_break = text.rfind("\n\n", start, end)
            sentence_break = text.rfind(". ", start, end)

            if paragraph_break != -1 and paragraph_break > start + (chunk_size // 2):
                end = paragraph_break + 2
            elif sentence_break != -1 and sentence_break > start + (chunk_size // 2):
                end = sentence_break + 2

        chunk_str = text[start:end].strip()
        if chunk_str:
            chunks.append(Chunk(index=index, text=chunk_str, char_count=len(chunk_str)))
            index += 1

        if end >= text_len:
            break

        # Move start forward, backing up by `overlap` so context carries over.
        start = max(end - overlap, start + 1)

    return chunks


if __name__ == "__main__":
    # Quick manual sanity check: `python chunking.py`
    sample = (
        "Priyanka is a software engineer returning to work after a career break. " * 3
        + "\n\n"
        + "She has experience in C#, .NET, Java, Python, Angular, and React. " * 3
        + "\n\n"
        + "This project builds a personal RAG assistant to prep for interviews. " * 3
    )
    result = chunk_text(sample, chunk_size=200, overlap=40)
    for c in result:
        print(f"--- chunk {c.index} ({c.char_count} chars) ---")
        print(c.text)
        print()
    print(f"Total chunks: {len(result)}")
