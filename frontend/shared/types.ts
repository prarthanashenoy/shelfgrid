export interface Book {
  id: number;
  external_key: string;
  title: string;
  authors: string;
  first_publish_year: number | null;
  page_count: number | null;
  subjects: string[];
  cover_id: number | null;
  description: string | null;
  source: string;
}

export interface SearchResponse {
  query: string;
  source: 'openlibrary' | 'seed';
  results: Book[];
}

export interface Shelf {
  id: number;
  slug: string;
  name: string;
  position: number;
  item_count: number;
  pages_read: number;
}

export interface ReadingLog {
  id: number;
  shelf_item_id: number;
  log_date: string;
  pages_read: number;
  note: string | null;
}

export interface ShelfItem {
  id: number;
  shelf_id: number;
  shelf_slug: string;
  created_at: string;
  book: {
    id: number;
    title: string;
    authors: string;
    page_count: number | null;
    cover_id: number | null;
    subjects: string[];
  };
  pages_read: number;
  last_logged_on: string | null;
  logs: ReadingLog[];
}

export interface InsightSummary {
  total_books_finished: number;
  total_pages_read: number;
  books_tracked: number;
  pages_last_7_days: number;
  log_entries: number;
}

export interface SubjectInsight {
  subject: string;
  books: number;
  pages: number;
}

export interface MonthlyInsight {
  month: string;
  pages: number;
  entries: number;
}
