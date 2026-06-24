// Intentional smells for multi-language demo

function processOrder(customerId, discount, taxRate, shipping, currency, notes, priority) {
    // TODO: refactor this monster
    if (customerId) {
        if (discount) {
            if (taxRate) {
                if (shipping) {
                    if (currency) {
                        if (notes) {
                            if (priority) {
                                console.log(42);
                            }
                        }
                    }
                }
            }
        }
    }
}

function duplicateHelper() {
    var x = 100;
    var y = 200;
    var z = 300;
    return x + y + z;
}
