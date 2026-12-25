
// Hindi - English language switch

const languageBtn = document.getElementById("languageBtn");
let currentLanguage = "en";

languageBtn.addEventListener("click", function () {
    currentLanguage = currentLanguage === "en" ? "hi" : "en";

    document.querySelectorAll("[data-en]").forEach(element => {
        element.innerHTML = element.dataset[currentLanguage];
    });

    languageBtn.textContent =
        currentLanguage === "en" ? "हिंदी" : "English";
});


// Sample location data (initial demo)

const locationData = {
    "Uttar Pradesh": {
        "Ghazipur": ["Ghazipur City", "Zamania", "Mohammadabad"],
        "Varanasi": ["Varanasi City", "Ramnagar"],
        "Lucknow": ["Lucknow City", "Mohanlalganj"],
        "Prayagraj": ["Prayagraj City", "Naini"]
    },
    "Bihar": {
        "Patna": ["Patna City", "Danapur"],
        "Gaya": ["Gaya City", "Bodh Gaya"],
        "Muzaffarpur": ["Muzaffarpur City"]
    },
    "Delhi": {
        "Central Delhi": ["Karol Bagh", "Paharganj"],
        "New Delhi": ["Connaught Place", "Chanakyapuri"],
        "South Delhi": ["Saket", "Mehrauli"]
    },
    "Rajasthan": {
        "Jaipur": ["Jaipur City", "Amer"],
        "Jodhpur": ["Jodhpur City", "Mandore"],
        "Udaipur": ["Udaipur City", "Gogunda"]
    },
    "Madhya Pradesh": {
        "Bhopal": ["Bhopal City", "Berasia"],
        "Indore": ["Indore City", "Mhow"],
        "Gwalior": ["Gwalior City", "Dabra"]
    }
};

const stateSelect = document.getElementById("state");
const districtSelect = document.getElementById("district");
const citySelect = document.getElementById("city");

function fillDropdown(select, items, placeholder) {
    select.innerHTML = `<option value="">${placeholder}</option>`;

    items.forEach(item => {
        const option = document.createElement("option");
        option.value = item;
        option.textContent = item;
        select.appendChild(option);
    });

    select.disabled = items.length === 0;
}

stateSelect.addEventListener("change", function () {
    const districts = Object.keys(locationData[this.value] || {});

    fillDropdown(districtSelect, districts, "Select District");
    fillDropdown(citySelect, [], "Select City");
});

districtSelect.addEventListener("change", function () {
    const state = stateSelect.value;
    const cities = locationData[state]?.[this.value] || [];

    fillDropdown(citySelect, cities, "Select City");
});

document.getElementById("locationBtn").addEventListener("click", function () {
    if (!stateSelect.value || !districtSelect.value || !citySelect.value) {
        alert("Please select State, District and City.");
        return;
    }

    alert(
        "Your selected location:\n" +
        stateSelect.value + "\n" +
        districtSelect.value + "\n" +
        citySelect.value
    );
});
