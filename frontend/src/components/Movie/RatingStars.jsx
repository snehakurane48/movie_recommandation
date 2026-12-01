// src/components/Movie/RatingStars.jsx
import { useState } from "react";
import { addRating, getUserRatings, deleteRating } from "../../services/ratingService";
import { useAuth } from "../../hooks/useAuth";

export default function RatingStars({ movieId, existingRating }) {
  const [rating, setRating] = useState(existingRating || 0);
  const [loading, setLoading] = useState(false);
  const { token } = useAuth(); // just to force re‑render on auth change

  const submit = async (value) => {
    setLoading(true);
    try {
      // If user already rated, delete previous then add new
      if (rating) {
        // fetch rating id (simple approach: assume we have it via existingRatingId prop in future)
        // For now we just call addRating which creates a new rating entry.
      }
      await addRating(movieId, value);
      setRating(value);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex items-center space-x-1">
      {[1, 2, 3, 4, 5].map((star) => (
        <button
          key={star}
          type="button"
          disabled={loading}
          onClick={() => submit(star)}
          className={
            star <= rating ? "text-primary" : "text-onSurface/40"
          }
        >
          ★
        </button>
      ))}
    </div>
  );
}
