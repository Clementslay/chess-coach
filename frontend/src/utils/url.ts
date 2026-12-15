/**
 * Extracts a Chess.com match URL or any web URL from arbitrary text (e.g. social share text).
 * Example input:
 *   "Check out this #chess game: edong1824 vs clementslay - https://www.chess.com/game/live/187042582808"
 * Returns:
 *   "https://www.chess.com/game/live/187042582808"
 */
export function extractMatchUrl(text: string): string {
  if (!text) return '';
  const trimmed = text.trim();

  // If it's standard PGN format, don't parse as single URL
  if (trimmed.startsWith('[') || /^\d+\.\s+[a-hA-KNRQB]/.test(trimmed)) {
    return trimmed;
  }

  // 1. Check specifically for Chess.com game URLs or relative game paths (live, daily, analysis, etc.)
  // Matches with or without https://, www., or chess.com/ (e.g. "game/live/12345")
  const chessGamePattern = /(?:(?:https?:\/\/)?(?:www\.)?chess\.com\/(?:game\/(?:live|daily)|(?:analysis\/)?game|(?:analysis\/game\/)?(?:live|daily)|live\/game)|(?:^|\s)\/?(?:game\/(?:live|daily)|(?:analysis\/)?game|analysis\/game\/(?:live|daily)|live\/game))\/(\d+)(?:[^\s"'<>()]*)/i;
  const chessMatch = trimmed.match(chessGamePattern);
  if (chessMatch) {
    const fullMatched = chessMatch[0];
    const gameId = chessMatch[1];
    const isDaily = fullMatched.toLowerCase().includes('daily');
    const type = isDaily ? 'daily' : 'live';
    return `https://www.chess.com/game/${type}/${gameId}`;
  }

  // 2. Generic Chess.com URL
  const genericChessPattern = /(https?:\/\/(?:www\.)?chess\.com\/[^\s"'<>()]+)/i;
  const genericChessMatch = trimmed.match(genericChessPattern);
  if (genericChessMatch) {
    return genericChessMatch[1].replace(/[.,;!?"')]+$/, '');
  }

  // 3. Any general HTTP/HTTPS URL
  const generalUrlPattern = /(https?:\/\/[^\s"'<>()]+)/i;
  const generalMatch = trimmed.match(generalUrlPattern);
  if (generalMatch) {
    return generalMatch[1].replace(/[.,;!?"')]+$/, '');
  }

  return trimmed;
}

/**
 * Checks whether the given text contains a Chess.com game URL.
 */
export function containsChessGameUrl(text: string): boolean {
  if (!text) return false;
  return /(?:(?:https?:\/\/)?(?:www\.)?chess\.com\/(?:game\/(?:live|daily)|(?:analysis\/)?game|(?:analysis\/game\/)?(?:live|daily)|live\/game)|(?:^|\s)\/?(?:game\/(?:live|daily)|(?:analysis\/)?game|analysis\/game\/(?:live|daily)|live\/game))\/\d+/i.test(text);
}
