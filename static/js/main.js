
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

// Modern NagarSetu Location Notification

function showLocationToast(message, isError = false) {
    const oldToast = document.getElementById("locationToast");

    if (oldToast) {
        oldToast.remove();
    }

    const toast = document.createElement("div");
    toast.id = "locationToast";

    toast.style.cssText = `
        position: fixed;
        top: 25px;
        right: 25px;
        z-index: 99999;
        max-width: 340px;
        width: calc(100% - 50px);
        padding: 20px;
        border-radius: 16px;
        background: rgba(20, 25, 40, 0.92);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border: 1px solid rgba(255,255,255,0.2);
        box-shadow: 0 12px 35px rgba(0,0,0,0.35);
        color: white;
        font-family: Arial, sans-serif;
        animation: locationToastIn 0.35s ease;
    `;

    const heading = document.createElement("div");
    heading.textContent = isError
        ? "⚠ Please select your location"
        : "✓ Location Selected";

    heading.style.cssText = `
        font-size: 17px;
        font-weight: bold;
        margin-bottom: 10px;
        color: ${isError ? "#ffb86b" : "#75e6b1"};
    `;

    const detail = document.createElement("div");
    detail.textContent = message;
    detail.style.cssText = `
        font-size: 14px;
        line-height: 1.8;
        color: #eeeeee;
    `;

    toast.appendChild(heading);
    toast.appendChild(detail);
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.transition = "opacity 0.4s ease";
        toast.style.opacity = "0";

        setTimeout(() => toast.remove(), 400);
    }, 3500);
}

const toastAnimation = document.createElement("style");
toastAnimation.textContent = `
    @keyframes locationToastIn {
        from {
            opacity: 0;
            transform: translateX(30px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
`;

document.head.appendChild(toastAnimation);

document.getElementById("locationBtn").addEventListener("click", function () {
    if (!stateSelect.value || !districtSelect.value || !citySelect.value) {
        showLocationToast("Please select State, District and City.", true);
        return;
    }

    showLocationToast(
        stateSelect.value + " • " +
        districtSelect.value + " • " +
        citySelect.value
    );
});