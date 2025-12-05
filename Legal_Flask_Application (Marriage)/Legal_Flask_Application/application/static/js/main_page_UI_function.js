$(document).ready(function () {

    $(".profile-icon button").click(function() {
        $("#profilePopup").toggle();
    });

    $("#settingsButton").click(function() {
        alert("Settings clicked!");
    });

    $("#logoutButton").click(function() {
        $.ajax({
            url: "/auth/logout", // Ensure this matches your Flask route\
            type: "POST",
            success: function (response) {
                window.location.href = "/auth/login"; // Ensure this matches your login URL
            },
            error: function (error) {
                console.error("Logout failed:", error);
                alert("Logout failed. Please try again.");
            },
        });
    });
});


function updateCategory() {
    const selectedCategory = document.getElementById('categoryDropdown').value;
    const updateCategoryUrl = document.getElementById('updateCategoryUrl').value;
    
    $.ajax({
      url: updateCategoryUrl,
      type: "POST",
      contentType: "application/json",
      data: JSON.stringify({ category: selectedCategory }),
      success: function(response) {
          console.log("Category updated:", response);
      },
      error: function(error) {
          console.error("Error updating category:", error);
      }
  });
}

function initializeTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    document.getElementById('theme').value = savedTheme;
}

function toggleTheme() {
    const themeSelect = document.getElementById('theme');
    const newTheme = themeSelect.value;
    
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
}

// Add event listener when document loads
document.addEventListener('DOMContentLoaded', () => {
    initializeTheme();
    document.getElementById('theme').addEventListener('change', toggleTheme);
});
  
function sendMessage() {
    const userMessage = document.getElementById('chatUserInput').value;
    const selectedCategory = document.getElementById('categoryDropdown').value;

    $.ajax({
        url: "{{ url_for('chat.chat') }}",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({ message: userMessage, category: selectedCategory }),
        success: function(response) {
            console.log("Response:", response);
            // Handle the response
        },
        error: function(error) {
            console.error("Error:", error);
        }
    });
}

function openNav() {
    document.getElementById("mySidenav").style.width = "250px";
    document.getElementById("main-area").style.marginLeft = "250px";
    document.getElementById("side-bar-button").classList.add("hidden");
}

function closeNav() {
    document.getElementById("mySidenav").style.width = "0";
    document.getElementById("main-area").style.marginLeft= "0";
    document.getElementById("side-bar-button").classList.remove("hidden");
}

function openForm() {
    document.getElementById("myForm").style.display = "block";
}

function closeForm() {
    document.getElementById("myForm").style.display = "none";
}

function settingPanel() {
    document.getElementById("setting-content-Dropdown").classList.toggle("show");
}

function openSettingsPanel() {
    document.getElementById("settingsPanel").style.display = "block";
}

function closeSettingsPanel() {
    document.getElementById("settingsPanel").style.display = "none";
}

function deleteAllChats() {
    const modal = document.getElementById('deleteConfirmModal');
    const confirmBtn = document.getElementById('confirmDelete');
    const cancelBtn = document.getElementById('cancelDelete');

    modal.style.display = "block";

    cancelBtn.onclick = function() {
        modal.style.display = "none";
    }

    confirmBtn.onclick = function() {
        modal.style.display = "none";
        
        fetch('/delete_all_chats', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('All chats deleted successfully!');
                window.conversationList.fetchConversations();
                window.conversationList.render();
            } else {
                alert('Failed to delete chats: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Error:', error);
        });
    }

    // Close modal when clicking outside
    window.onclick = function(event) {
        if (event.target == modal) {
            modal.style.display = "none";
        }
    }
}

function syncTopicDropdowns() {
    const settingsTopicDropdown = document.getElementById('topic');
    const headerTopicDropdown = document.getElementById('categoryDropdown');

    // Sync when settings dropdown changes
    settingsTopicDropdown.addEventListener('change', function() {
        headerTopicDropdown.value = this.value;
        updateCategory(); // Existing function call
    });

    // Sync when header dropdown changes
    headerTopicDropdown.addEventListener('change', function() {
        settingsTopicDropdown.value = this.value;
        updateCategory(); // Existing function call
    });
}

// Function to fetch and apply user permissions to category dropdown
function initializeCategoryPermissions() {
    const userId = document.getElementById('userId').value;
    const categoryDropdown = document.getElementById('categoryDropdown');
    const settingsTopicDropdown = document.getElementById('topic');

    // Fetch user permissions
    fetch(`/user/${userId}/permissions`)
        .then(response => response.json())
        .then(permissionString => {
            let permissions = permissionString ? permissionString.split(',') : [];

            // Check if the user is an admin (you may need to fetch the user's role)
            fetch(`/admin/user/${userId}/role`) // Hypothetical endpoint to get user role
                .then(response => response.json())
                .then(userData => {
                    if (userData.role === 'admin') {
                        // Ensure admin has all permissions
                        const allCategories = ['Science', 'Apologetic', 'Ethic', 'Marriage'];
                        permissions = allCategories;

                        // Update the permissions on the server to include all categories
                        fetch(`/user/${userId}/permissions`, {
                            method: 'PUT',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({ permissions: permissions.join(',') })
                        })
                        .then(response => response.json())
                        .then(response => {
                            if (!response.success) {
                                console.error('Failed to update admin permissions:', response.message);
                            }
                        })
                        .catch(error => {
                            console.error('Error updating admin permissions:', error);
                        });
                    }

                    // Update the dropdown based on permissions
                    Array.from(categoryDropdown.options).forEach(option => {
                        if (!permissions.includes(option.value)) {
                            option.disabled = true;
                            option.style.color = '#999';
                            option.style.backgroundColor = '#f5f5f5';
                        } else {
                            option.disabled = false; // Ensure the option is enabled
                            option.style.color = ''; // Reset styling
                            option.style.backgroundColor = '';
                        }
                    });

                    // If current selection is disabled, select first enabled option
                    if (categoryDropdown.selectedOptions[0].disabled) {
                        const firstEnabledOption = Array.from(categoryDropdown.options)
                            .find(option => !option.disabled);
                        if (firstEnabledOption) {
                            categoryDropdown.value = firstEnabledOption.value;
                            updateCategory();
                        }
                    }

                    Array.from(settingsTopicDropdown.options).forEach(option => {
                        if (!permissions.includes(option.value)) {
                            option.disabled = true;
                            option.style.color = '#999';
                            option.style.backgroundColor = '#f5f5f5';
                        } else {
                            option.disabled = false;
                            option.style.color = '';
                            option.style.backgroundColor = '';
                        }
                    });

                    if (settingsTopicDropdown.selectedOptions[0].disabled) {
                        const firstEnabledOption = Array.from(settingsTopicDropdown.options)
                            .find(option => !option.disabled);
                        if (firstEnabledOption) {
                            settingsTopicDropdown.value = firstEnabledOption.value;
                            updateCategory();
                        }
                    }
                })
                .catch(error => {
                    console.error('Error fetching user role:', error);
                });
        })
        .catch(error => {
            console.error('Error fetching permissions:', error);
        });
}


// Update permissions after they're changed in the permission box
function refreshCategoryPermissions(permissions) {
    const categoryDropdown = document.getElementById('categoryDropdown');
    const settingsTopicDropdown = document.getElementById('topic');
    const permissionArray = permissions.split(',');
    
    Array.from(categoryDropdown.options).forEach(option => {
        const isPermitted = permissionArray.includes(option.value);
        option.disabled = !isPermitted;
        option.style.color = isPermitted ? '' : '#999';
        option.style.backgroundColor = isPermitted ? '' : '#f5f5f5';
    });

    // If current selection is now disabled, select first enabled option
    if (categoryDropdown.selectedOptions[0].disabled) {
        const firstEnabledOption = Array.from(categoryDropdown.options)
            .find(option => !option.disabled);
        if (firstEnabledOption) {
            categoryDropdown.value = firstEnabledOption.value;
            updateCategory();
        }
    }

    Array.from(settingsTopicDropdown.options).forEach(option => {
        const isPermitted = permissionArray.includes(option.value);
        option.disabled = !isPermitted;
        option.style.color = isPermitted ? '' : '#999';
        option.style.backgroundColor = isPermitted ? '' : '#f5f5f5';
    });

    // If current selection is now disabled, select first enabled option
    if (settingsTopicDropdown.selectedOptions[0].disabled) {
        const firstEnabledOption = Array.from(settingsTopicDropdown.options)
            .find(option => !option.disabled);
        if (firstEnabledOption) {
            settingsTopicDropdown.value = firstEnabledOption.value;
            updateCategory();
        }
    }
}

// Modify the existing updatePermissions function
function updatePermissions(userId, confirmButton) {
    const permissionBox = confirmButton.closest('.permission-box');
    const checkboxes = permissionBox.querySelectorAll('input[type="checkbox"]');
    const selectedPermissions = Array.from(checkboxes)
        .filter(cb => cb.checked)
        .map(cb => cb.name)
        .join(',');

    fetch(`/user/${userId}/permissions`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ permissions: selectedPermissions })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.json();
    })
    .then(response => {
        if (response.success) {
            permissionBox.remove();
            document.querySelector('.permission-backdrop')?.remove();
            
            // Update dropdown permissions
            refreshCategoryPermissions(selectedPermissions);
            
            Swal.fire({
                title: 'Updated!',
                text: 'Document permissions updated successfully.',
                icon: 'success',
                confirmButtonColor: '#3085d6',
                timer: 1500
            });
        } else {
            throw new Error(response.message || 'Failed to update permissions');
        }
    })
    .catch(error => {
        console.error('Error updating permissions:', error);
        Swal.fire({
            title: 'Error!',
            text: error.message || 'Failed to update permissions. Please try again.',
            icon: 'error',
            confirmButtonColor: '#3085d6'
        });
    });
}

// Close the dropdown if the user clicks outside of it
window.onclick = function(event) {
    if (!event.target.matches('.profile-icon')) {
        var dropdowns = document.getElementsByClassName("dropdown-content");
        var i;
        for (i = 0; i < dropdowns.length; i++) {
        var openDropdown = dropdowns[i];
        if (openDropdown.classList.contains('show')) {
            openDropdown.classList.remove('show');
        }
        }
    }
}