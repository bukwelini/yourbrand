import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const imageBase = `${import.meta.env.BASE_URL}images/`;

const slides = [
  {
    eyebrow: "SHOP THE MARKETPLACE",
    title: "Find something made for you.",
    description:
      "From vibrant fabrics to everyday essentials, discover products from businesses across Nigeria.",
    image:
      "fashion/fabrics-and-tailoring-materials/fabrics-and-tailoring-materials.jpg",
    imageAlt: "Colorful fabrics displayed at a local market stall",
    link: "/products",
    linkLabel: "Explore products",
  },
  {
    eyebrow: "SERVICES NEAR YOU",
    title: "Local know-how, right around the corner.",
    description:
      "Meet skilled people and find the services you need, all in one place.",
    image:
      "archive/installation-and-technical-services/construction-and-artisan-services/construction-and-artisan-services.jpg",
    imageAlt: "A tradesperson working on a building project",
    link: "/search?q=construction",
    linkLabel: "Find a service",
  },
  {
    eyebrow: "DISCOVER YOUR COMMUNITY",
    title: "Your next local favorite is closer than you think.",
    description:
      "Get to know the independent businesses bringing ideas, skills, and great finds to life.",
    image:
      "archive/installation-and-technical-services/auto-mechanics-and-diagnostics/auto-mechanics-and-diagnostics.jpg",
    imageAlt: "A mechanic working on a vehicle in a repair shop",
    link: "/search",
    linkLabel: "Discover businesses",
  },
];

export default function HomeCarousel() {
  const [activeSlide, setActiveSlide] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }

    const timer = window.setInterval(() => {
      setActiveSlide((current) => (current + 1) % slides.length);
    }, 6000);
    return () => window.clearInterval(timer);
  }, [activeSlide, paused]);

  function showSlide(index: number) {
    setActiveSlide((index + slides.length) % slides.length);
  }

  return (
    <section
      className="home-carousel"
      aria-label="Discover YourBrand"
      aria-roledescription="carousel"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
          setPaused(false);
        }
      }}
    >
      {slides.map((slide, index) => (
        <img
          key={slide.image}
          className={`home-carousel-image${index === activeSlide ? " is-active" : ""}`}
          src={`${imageBase}${slide.image}`}
          alt={slide.imageAlt}
          loading={index === 0 ? "eager" : "lazy"}
          decoding="async"
          fetchPriority={index === 0 ? "high" : "auto"}
          aria-hidden={index !== activeSlide}
        />
      ))}
      <div className="home-carousel-shade" />
      <div className="home-carousel-content" aria-live="off">
        <div
          className="home-carousel-copy"
          role="group"
          aria-roledescription="slide"
          aria-label={`${activeSlide + 1} of ${slides.length}`}
        >
          <p className="home-carousel-eyebrow">{slides[activeSlide].eyebrow}</p>
          <h2>{slides[activeSlide].title}</h2>
          <p className="home-carousel-description">
            {slides[activeSlide].description}
          </p>
          <Link className="button home-carousel-cta" to={slides[activeSlide].link}>
            {slides[activeSlide].linkLabel}
            <span aria-hidden="true">→</span>
          </Link>
        </div>
        <div className="home-carousel-controls" aria-label="Carousel controls">
          <button
            className="home-carousel-arrow"
            type="button"
            aria-label="Previous slide"
            onClick={() => showSlide(activeSlide - 1)}
          >
            <span aria-hidden="true">←</span>
          </button>
          <div className="home-carousel-dots">
            {slides.map((slide, index) => (
              <button
                key={slide.image}
                type="button"
                className={`home-carousel-dot${index === activeSlide ? " is-active" : ""}`}
                aria-label={`Show slide ${index + 1}: ${slide.eyebrow.toLowerCase()}`}
                aria-current={index === activeSlide ? "true" : undefined}
                onClick={() => showSlide(index)}
              />
            ))}
          </div>
          <button
            className="home-carousel-arrow"
            type="button"
            aria-label="Next slide"
            onClick={() => showSlide(activeSlide + 1)}
          >
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>
    </section>
  );
}
