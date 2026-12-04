(() => {
  const address = document.querySelector("#id_address, #id_pickup_address");
  const city = document.querySelector("#id_city");
  const state = document.querySelector("#id_state");
  const postcode = document.querySelector("#id_postcode");
  const suggestions = document.querySelector("#address-suggestions");
  if (!address || !city || !state || !postcode || !suggestions) return;

  const savedAddressSelect = document.querySelector("#id_saved_address");
  savedAddressSelect?.addEventListener("change", () => {
    const option = savedAddressSelect.selectedOptions[0];
    if (!option?.dataset.address) return;
    address.value = option.dataset.address;
    city.value = option.dataset.city || "";
    state.value = option.dataset.state || "";
    postcode.value = option.dataset.postcode || "";
  });

  let timer;
  let controller;
  let results = [];
  address.addEventListener("input", () => {
    clearTimeout(timer);
    suggestions.replaceChildren();
    results = [];
    const query = address.value.trim();
    if (query.length < 4) return;
    timer = setTimeout(async () => {
      controller?.abort();
      controller = new AbortController();
      try {
        const url = new URL("https://photon.komoot.io/api/");
        url.search = new URLSearchParams({ q: query, countrycode: "in", limit: "10", lang: "en" });
        ["house", "street", "locality", "district", "city"].forEach((layer) => url.searchParams.append("layer", layer));
        const response = await fetch(url, { signal: controller.signal, headers: { Accept: "application/json" } });
        if (!response.ok) return;
        const data = await response.json();
        results = data.features || [];
        suggestions.replaceChildren(...results.map((feature, index) => {
          const props = feature.properties;
          const label = [props.housenumber, props.name, props.street, props.district, props.city || props.town || props.village || props.municipality, props.state, props.postcode]
            .filter((part, index, all) => part && all.indexOf(part) === index).join(", ");
          const option = document.createElement("button");
          option.type = "button";
          option.className = "address-suggestion";
          option.textContent = label;
          option.addEventListener("click", () => applyResult(index, label));
          return option;
        }));
      } catch (error) {
        if (error.name !== "AbortError") console.info("Address suggestions are temporarily unavailable.");
      }
    }, 450);
  });

  function applyResult(index, label) {
    const result = results[index];
    if (!result) return;
    address.value = label;
    suggestions.replaceChildren();
    const props = result.properties;
    const placeCity = props.city || props.town || props.village || props.municipality;
    city.value = placeCity || "";
    if (props.state) {
      const match = [...state.options].find((option) => option.value.toLowerCase() === props.state.toLowerCase());
      state.value = match?.value || "";
    } else {
      state.value = "";
    }
    postcode.value = props.postcode && /^[0-9]{6}$/.test(props.postcode) ? props.postcode : "";
  }
})();
