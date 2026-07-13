'use client';

import { useCallback, useState } from 'react';

type Slide = {
  src: string;
  alt: string;
  caption: string;
};

type SampleReportCarouselProps = {
  slides: Slide[];
};

export function SampleReportCarousel({ slides }: SampleReportCarouselProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const slideCount = slides.length;

  const goTo = useCallback(
    (index: number) => {
      if (slideCount === 0) {
        return;
      }
      const normalized = (index + slideCount) % slideCount;
      setActiveIndex(normalized);
    },
    [slideCount],
  );

  if (slideCount === 0) {
    return null;
  }

  const activeSlide = slides[activeIndex];

  return (
    <div className="sample-report-carousel" aria-roledescription="carousel" aria-label="Sample report screenshots">
      <figure className="sample-report-carousel__frame">
        <img
          key={activeSlide.src}
          src={activeSlide.src}
          alt={activeSlide.alt}
          className="sample-report-carousel__image"
        />
        <figcaption className="sample-report-carousel__caption">{activeSlide.caption}</figcaption>
      </figure>

      <div className="sample-report-carousel__controls">
        <button
          type="button"
          className="sample-report-carousel__nav"
          aria-label="Previous screenshot"
          onClick={() => goTo(activeIndex - 1)}
        >
          ←
        </button>

        <div className="sample-report-carousel__dots" role="tablist" aria-label="Choose screenshot">
          {slides.map((slide, index) => (
            <button
              key={slide.src}
              type="button"
              role="tab"
              aria-selected={index === activeIndex}
              aria-label={`Screenshot ${index + 1} of ${slideCount}`}
              className={`sample-report-carousel__dot${index === activeIndex ? ' sample-report-carousel__dot--active' : ''}`}
              onClick={() => goTo(index)}
            />
          ))}
        </div>

        <button
          type="button"
          className="sample-report-carousel__nav"
          aria-label="Next screenshot"
          onClick={() => goTo(activeIndex + 1)}
        >
          →
        </button>
      </div>
    </div>
  );
}
