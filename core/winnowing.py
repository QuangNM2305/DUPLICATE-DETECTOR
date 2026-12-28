"""Source code tokenization and Winnowing fingerprinting for Python, C, and C++."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import re
import tokenize

_PYTHON_KEYWORDS = frozenset({
    "and", "as", "assert", "async", "await", "break", "class", "continue",
    "def", "del", "elif", "else", "except", "False", "finally", "for", "from",
    "global", "if", "import", "in", "is", "lambda", "None", "nonlocal", "not",
    "or", "pass", "raise", "return", "True", "try", "while", "with", "yield",
})

_C_CPP_KEYWORDS = frozenset({
    "auto", "bool", "break", "case", "char", "class", "const", "constexpr",
    "continue", "default", "delete", "do", "double", "else", "enum", "explicit",
    "extern", "false", "float", "for", "goto", "if", "inline", "int", "long",
    "namespace", "new", "nullptr", "operator", "private", "protected", "public",
    "return", "short", "signed", "sizeof", "static", "struct", "switch",
    "template", "this", "throw", "true", "try", "typedef", "typename", "union",
    "unsigned", "using", "virtual", "void", "volatile", "while",
})

_C_COMMENT_OR_STRING = re.compile(
    r"//[^\n]*|/\*[\s\S]*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'"
)
_C_TOKEN_RE = re.compile(
    r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?|==|!=|<=|>=|&&|\|\||<<|>>|->|::|[^\s]"
)


@dataclass(frozen=True)
class Fingerprint:
    """Single Winnowing fingerprint recording hash value and k-gram start index."""

    value: int
    position: int


@dataclass(frozen=True)
class CodeComparisonResult:
    """Result of comparing two source code submissions via Winnowing."""

    similarity: float
    matched_fingerprints: int
    total_fingerprints_a: int
    total_fingerprints_b: int
    shared_hashes: list[int]
    tokens_a: list[str]
    tokens_b: list[str]
    matched_token_indices_a: list[int]
    matched_token_indices_b: list[int]


def _tokenize_python(source: str) -> list[str]:
    tokens: list[str] = []
    try:
        gen = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in gen:
            if tok.type in (
                tokenize.COMMENT,
                tokenize.NL,
                tokenize.NEWLINE,
                tokenize.INDENT,
                tokenize.DEDENT,
                tokenize.ENDMARKER,
                tokenize.ENCODING,
            ):
                continue
            if tok.type == tokenize.NAME:
                tokens.append(tok.string if tok.string in _PYTHON_KEYWORDS else "ID")
            elif tok.type == tokenize.NUMBER:
                tokens.append("NUM")
            elif tok.type == tokenize.STRING:
                tokens.append("STR")
            else:
                tokens.append(tok.string)
    except tokenize.TokenError:
        # Fallback for partial/malformed snippets.
        cleaned = re.sub(r"#[^\n]*", "", source)
        for raw in _C_TOKEN_RE.findall(cleaned):
            if raw[0].isdigit():
                tokens.append("NUM")
            elif raw in _PYTHON_KEYWORDS:
                tokens.append(raw)
            elif raw[0].isalpha() or raw[0] == "_":
                tokens.append("ID")
            else:
                tokens.append(raw)
    return tokens


def _tokenize_c_cpp(source: str) -> list[str]:
    def _replace(match: re.Match[str]) -> str:
        text = match.group(0)
        if text.startswith("//") or text.startswith("/*"):
            return " "
        return " STR "

    stripped = _C_COMMENT_OR_STRING.sub(_replace, source)
    tokens: list[str] = []
    for raw in _C_TOKEN_RE.findall(stripped):
        if raw == "STR":
            tokens.append("STR")
        elif raw[0].isdigit():
            tokens.append("NUM")
        elif raw in _C_CPP_KEYWORDS:
            tokens.append(raw)
        elif raw[0].isalpha() or raw[0] == "_":
            tokens.append("ID")
        else:
            tokens.append(raw)
    return tokens


def normalize_code_tokens(source: str, language: str = "python") -> list[str]:
    """Strip comments, normalize literals/identifiers, and return token sequence."""
    lang = language.lower()
    if lang == "python":
        return _tokenize_python(source)
    if lang in ("c", "cpp", "c++"):
        return _tokenize_c_cpp(source)
    raise ValueError(f"Unsupported language: {language!r}")


def _kgram_hash(tokens: list[str]) -> int:
    joined = " ".join(tokens).encode("utf-8")
    digest = hashlib.blake2b(joined, digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=False)


def winnowing_fingerprints(
    tokens: list[str],
    k_gram: int = 5,
    window_w: int = 4,
) -> list[Fingerprint]:
    """Select fingerprints via the Winnowing algorithm (Schleimer et al., 2003)."""
    if k_gram < 1:
        raise ValueError("k_gram must be >= 1.")
    if window_w < 1:
        raise ValueError("window_w must be >= 1.")
    if not tokens:
        return []

    if len(tokens) < k_gram:
        return [Fingerprint(value=_kgram_hash(tokens), position=0)]

    hashes = [_kgram_hash(tokens[i : i + k_gram]) for i in range(len(tokens) - k_gram + 1)]
    if len(hashes) <= window_w:
        min_idx = min(range(len(hashes)), key=lambda i: (hashes[i], -i))
        return [Fingerprint(value=hashes[min_idx], position=min_idx)]

    selected: list[Fingerprint] = []
    last_pos = -1
    for start in range(len(hashes) - window_w + 1):
        # Rightmost minimum breaks ties (standard Winnowing rule).
        win_min_pos = start
        win_min_val = hashes[start]
        for idx in range(start + 1, start + window_w):
            if hashes[idx] <= win_min_val:
                win_min_val = hashes[idx]
                win_min_pos = idx
        if win_min_pos != last_pos:
            selected.append(Fingerprint(value=win_min_val, position=win_min_pos))
            last_pos = win_min_pos
    return selected


def compare_code_sources(
    source_a: str,
    source_b: str,
    language: str = "python",
    k_gram: int = 5,
    window_w: int = 4,
) -> CodeComparisonResult:
    """Compare two source code files using normalized tokens and Winnowing."""
    tokens_a = normalize_code_tokens(source_a, language=language)
    tokens_b = normalize_code_tokens(source_b, language=language)
    fps_a = winnowing_fingerprints(tokens_a, k_gram=k_gram, window_w=window_w)
    fps_b = winnowing_fingerprints(tokens_b, k_gram=k_gram, window_w=window_w)

    set_a = {fp.value for fp in fps_a}
    set_b = {fp.value for fp in fps_b}
    shared = sorted(set_a & set_b)
    union_size = len(set_a | set_b)
    similarity = (len(shared) / union_size) if union_size > 0 else 0.0

    shared_set = set(shared)
    matched_idx_a: set[int] = set()
    for fp in fps_a:
        if fp.value in shared_set:
            matched_idx_a.update(range(fp.position, min(len(tokens_a), fp.position + k_gram)))
    matched_idx_b: set[int] = set()
    for fp in fps_b:
        if fp.value in shared_set:
            matched_idx_b.update(range(fp.position, min(len(tokens_b), fp.position + k_gram)))

    return CodeComparisonResult(
        similarity=similarity,
        matched_fingerprints=len(shared),
        total_fingerprints_a=len(set_a),
        total_fingerprints_b=len(set_b),
        shared_hashes=shared,
        tokens_a=tokens_a,
        tokens_b=tokens_b,
        matched_token_indices_a=sorted(matched_idx_a),
        matched_token_indices_b=sorted(matched_idx_b),
    )
