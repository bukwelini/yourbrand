import { useEffect, useId, useMemo, useState } from "react";

import { getNigeriaLocations } from "../../services/businesses";
import type { NigeriaStateOption } from "../../types/business";

export default function NigeriaLocationFields({
  state,
  city,
  onChange,
}: {
  state: string;
  city: string;
  onChange: (state: string, city: string) => void;
}) {
  const [locations, setLocations] = useState<NigeriaStateOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [stateSearch, setStateSearch] = useState("");
  const [citySearch, setCitySearch] = useState("");
  const id = useId();
  const stateId = `nigeria-state-${id}`;
  const stateSearchId = `nigeria-state-search-${id}`;
  const cityId = `nigeria-city-${id}`;
  const citySearchId = `nigeria-city-search-${id}`;

  useEffect(() => {
    const controller = new AbortController();
    getNigeriaLocations(controller.signal)
      .then(setLocations)
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not load Nigerian locations.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    setCitySearch("");
  }, [state]);

  const stateOptions = useMemo(() => {
    const query = stateSearch.trim().toLocaleLowerCase();
    return locations.filter(
      (item) =>
        item.name === state || !query || item.name.toLocaleLowerCase().includes(query),
    );
  }, [locations, state, stateSearch]);
  const cities = locations.find((item) => item.name === state)?.cities ?? [];
  const cityOptions = useMemo(() => {
    const query = citySearch.trim().toLocaleLowerCase();
    return cities.filter(
      (item) =>
        item === city || !query || item.toLocaleLowerCase().includes(query),
    );
  }, [cities, city, citySearch]);

  function changeState(nextState: string) {
    setCitySearch("");
    onChange(nextState, "");
  }

  return (
    <>
      <div className="filter-field nigeria-location-control">
        <label htmlFor={stateId}>State</label>
        <input
          aria-label="Search Nigerian states"
          disabled={loading || Boolean(error)}
          id={stateSearchId}
          placeholder="Search states"
          type="search"
          value={stateSearch}
          onChange={(event) => setStateSearch(event.target.value)}
        />
        <select
          autoComplete="address-level1"
          disabled={loading || Boolean(error)}
          id={stateId}
          value={state}
          onChange={(event) => changeState(event.target.value)}
        >
          <option value="">Select a state</option>
          {stateOptions.map((item) => (
            <option key={item.name} value={item.name}>
              {item.name}
            </option>
          ))}
        </select>
      </div>
      <div className="filter-field nigeria-location-control">
        <label htmlFor={cityId}>City</label>
        <input
          aria-label="Search cities"
          disabled={!state || loading || Boolean(error)}
          id={citySearchId}
          placeholder={state ? "Search cities and towns" : "Select a state first"}
          type="search"
          value={citySearch}
          onChange={(event) => setCitySearch(event.target.value)}
        />
        <select
          autoComplete="address-level2"
          disabled={!state || loading || Boolean(error)}
          id={cityId}
          value={city}
          onChange={(event) => onChange(state, event.target.value)}
        >
          <option value="">{state ? "Select a city" : "Select a state first"}</option>
          {cityOptions.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>
      {error && <p className="inline-error form-span" role="alert">{error}</p>}
    </>
  );
}
