from typing import List

from .token_utils import get_token_counter

class SemanticTextSplitter:
    def __init__(self, chunk_size: int = 1048, overlap_size=128, model_name: str = "gpt-4o-mini"):
        """
        Initialize the text splitter with chunk size and model name parameters.
        
        Args:
            chunk_size (int): Maximum number of tokens per chunk
            model_name (str): Model name for token counting
        """
        self.chunk_size = chunk_size
        self.overlap_size = overlap_size
        print('chunk_size', self.chunk_size, ' | ', 'overlap_size', self.overlap_size)
        self.token_counter = get_token_counter(model_name)
        self.passage_boundaries = ['\n\n', '\n']
        self.sentence_boundaries = ['。', '.', '！', '!', '？', '?', '；', ';']


    def split(self, text: str) -> List[str]:
        """
        Split text into chunks based on both token count, overlap size and semantic boundaries.
        """
        chunks = []
        start = 0
        text_len = len(text)

        han_chars = sum(1 for ch in text if '\u4e00' <= ch <= '\u9fa5')
        ratio = han_chars / text_len

        token_type = 0.75 if ratio > 0.5 else 4

        while start < text_len:
            # Calculate the end position based on max_token_length
            end = min(start + int(self.chunk_size * token_type), text_len) # assume each token is 4 characters

            # Get the current text fragment
            current_chunk = text[start:end]

            # Limit the length of the token to be within the chunk_size.
            chunk_token = self.token_counter.encode(current_chunk)
            # print('chunk_token',len(chunk_token),'self.chunk_size',self.chunk_size)

            if len(chunk_token) > self.chunk_size:
                current_chunk = self.token_counter.decode(chunk_token[:self.chunk_size])
                end = start + len(current_chunk)

            # Find the rightmost semantic boundary within the current fragment
            if end != text_len:
                boundary_pos = -1
                boundary_str = ''
                for boundary in self.passage_boundaries:
                    pos = current_chunk.rfind(boundary)
                    if pos != -1 and pos > boundary_pos:
                        boundary_pos = pos
                        boundary_str = boundary

                # If a boundary is found, adjust the end position
                if boundary_pos != -1:
                    end = start + boundary_pos + len(boundary_str)
                else:
                    for boundary in self.sentence_boundaries:
                        pos = current_chunk.rfind(boundary)
                        if pos != -1 and pos > boundary_pos:
                            boundary_pos = pos
                            boundary_str = boundary
                    if boundary_pos != -1:
                        end = start + boundary_pos + len(boundary_str)


            # Add the processed text chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # Move to the next start position
            # Find the leftmost semantic boundary within the overlap range
            overlap_start = max(start, end - int(self.overlap_size * token_type))
            overlap_chunk = text[overlap_start:end]
            overlap_chunk_token = self.token_counter.encode(overlap_chunk)
            overlap_chunk = self.token_counter.decode(overlap_chunk_token[-self.overlap_size:])
            overlap_start = end - len(overlap_chunk)
            if overlap_start <= start or end == text_len:
                start = end
            else:
                boundary_pos = -1
                boundary_str = ''
                for boundary in self.sentence_boundaries:
                    pos = overlap_chunk.find(boundary)
                    if pos != -1 and pos < boundary_pos or boundary_pos == -1:
                        boundary_pos = pos
                        boundary_str = boundary

                # If a boundary is found within the overlap, move start to the position after the boundary
                if boundary_pos != -1:
                    start = overlap_start + boundary_pos + len(boundary_str)
                else:
                    start = overlap_start

        return chunks