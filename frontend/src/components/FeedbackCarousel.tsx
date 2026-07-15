'use client';

import { useState } from 'react';

type Testimonial = {
  quote: string;
  author: string;
};

type FeedbackCarouselProps = {
  testimonials: Testimonial[];
};

export function FeedbackCarousel({ testimonials }: FeedbackCarouselProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const total = testimonials.length;

  if (!total) {
    return null;
  }

  const active = testimonials[activeIndex];

  function goTo(index: number) {
    setActiveIndex((index + total) % total);
  }

  return (
    <div className="feedback-carousel">
      <article className="social-proof-card feedback-carousel__slide" aria-live="polite">
        <p className="eyebrow">Candidate feedback</p>
        <blockquote>{active.quote}</blockquote>
        <p className="social-proof-card__author">{active.author}</p>
      </article>

      {total > 1 ? (
        <div className="feedback-carousel__controls" aria-label="Testimonial navigation">
          <button
            type="button"
            className="feedback-carousel__nav"
            aria-label="Previous testimonial"
            onClick={() => goTo(activeIndex - 1)}
          >
            ‹
          </button>
          <div className="feedback-carousel__dots" role="tablist" aria-label="Testimonials">
            {testimonials.map((testimonial, index) => (
              <button
                key={testimonial.author}
                type="button"
                role="tab"
                aria-selected={index === activeIndex}
                aria-label={`Show testimonial ${index + 1}`}
                className={`feedback-carousel__dot${index === activeIndex ? ' feedback-carousel__dot--active' : ''}`}
                onClick={() => goTo(index)}
              />
            ))}
          </div>
          <button
            type="button"
            className="feedback-carousel__nav"
            aria-label="Next testimonial"
            onClick={() => goTo(activeIndex + 1)}
          >
            ›
          </button>
        </div>
      ) : null}
    </div>
  );
}
