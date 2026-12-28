/**
 * Global Reusable Pagination Builder for Fundlense-AI
 *
 * @param {Object} options Configuration options
 * @param {Object} options.pagination - { page_no: number, total_page: number, total: number }
 * @param {string} [options.controlsContainerId='paginationControls'] - ID of <ul> element for page buttons
 * @param {string} [options.infoContainerId='paginationInfo'] - ID of element showing page info text
 * @param {string} [options.onPageChangeFunctionName='fetchData'] - String name of global JS function to trigger (e.g. 'fetchTransactions')
 * @param {string} [options.activeClass='active bg-info text-dark fw-bold border-info'] - Active button styling
 * @param {string} [options.defaultClass='bg-dark text-light border-secondary'] - Default button styling
 */
window.renderGlobalPagination = function(options) {
    const {
        pagination = { page_no: 1, total_page: 1, total: 0 },
        controlsContainerId = 'paginationControls',
        infoContainerId = 'paginationInfo',
        onPageChangeFunctionName = 'fetchTransactions',
        activeClass = 'active bg-info text-dark fw-bold border-info',
        defaultClass = 'bg-dark text-light border-secondary'
    } = options;

    const infoEl = document.getElementById(infoContainerId);
    const ulEl = document.getElementById(controlsContainerId);

    if (infoEl) {
        infoEl.textContent = `Page ${pagination.page_no} of ${pagination.total_page} (${pagination.total} records total)`;
    }

    if (!ulEl) return;
    ulEl.innerHTML = '';

    // If only 1 page or zero total pages, don't show buttons
    if (!pagination.total_page || pagination.total_page <= 1) return;

    const currentPage = pagination.page_no;
    const totalPages = pagination.total_page;

    // --- 1. Previous Button ---
    const prevDisabled = currentPage <= 1 ? 'disabled' : '';
    const prevOnClick = currentPage > 1 ? `${onPageChangeFunctionName}(${currentPage - 1})` : '';
    ulEl.innerHTML += `
        <li class="page-item ${prevDisabled}">
            <button class="page-link ${defaultClass}" ${prevOnClick ? `onclick="${prevOnClick}"` : ''}>Prev</button>
        </li>
    `;

    // --- 2. Dynamic Page Numbers with Smart Ellipsis ---
    const range = [];
    for (let i = 1; i <= totalPages; i++) {
        if (i === 1 || i === totalPages || (i >= currentPage - 1 && i <= currentPage + 1)) {
            range.push(i);
        }
    }

    let l = 0;
    for (let i of range) {
        if (l) {
            if (i - l === 2) {
                range.push(l + 1);
            } else if (i - l !== 1) {
                ulEl.innerHTML += `
                    <li class="page-item disabled">
                        <span class="page-link bg-dark text-secondary border-secondary">...</span>
                    </li>
                `;
            }
        }

        const btnClass = i === currentPage ? activeClass : defaultClass;
        ulEl.innerHTML += `
            <li class="page-item">
                <button class="page-link ${btnClass}" onclick="${onPageChangeFunctionName}(${i})">${i}</button>
            </li>
        `;
        l = i;
    }

    // --- 3. Next Button ---
    const nextDisabled = currentPage >= totalPages ? 'disabled' : '';
    const nextOnClick = currentPage < totalPages ? `${onPageChangeFunctionName}(${currentPage + 1})` : '';
    ulEl.innerHTML += `
        <li class="page-item ${nextDisabled}">
            <button class="page-link ${defaultClass}" ${nextOnClick ? `onclick="${nextOnClick}"` : ''}>Next</button>
        </li>
    `;
};