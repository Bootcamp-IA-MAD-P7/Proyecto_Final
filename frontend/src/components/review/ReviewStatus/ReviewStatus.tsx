import type { components } from "../../../api/schema";
import { formatDateTime, formatPublicationMode, formatReviewStatus } from "../../../presentation";
import { StatusBadge } from "../../ui/StatusBadge/StatusBadge";
import styles from "./ReviewStatus.module.css";

type Result = components["schemas"]["Result"];

interface ReviewStatusProps {
  result: Result;
  /** Only the teacher is told the review state and its deadline. */
  showReview: boolean;
  timeZone?: string;
}

/** State of the review, its deadline in local time and the publication with its mode (spec frontend-experience). */
export function ReviewStatus({ result, showReview, timeZone }: ReviewStatusProps) {
  const { publication, review } = result;
  if (publication.status === "published" && publication.mode && publication.published_at) {
    return <div className={styles.status}>
      <StatusBadge tone="success">{formatPublicationMode(publication.mode)}</StatusBadge>
      <p>Versión {publication.result_version} publicada el {formatDateTime(publication.published_at, timeZone)}. Solo lectura.</p>
    </div>;
  }
  if (!showReview) return null;
  return <div className={styles.status}>
    <StatusBadge tone={review.status === "pending" ? "warning" : "info"}>{formatReviewStatus(review.status)}</StatusBadge>
    <p>Versión {result.result_version}. Si no lo apruebas antes, se publicará automáticamente el <strong>{formatDateTime(review.review_due_at, timeZone)}</strong>.</p>
  </div>;
}
