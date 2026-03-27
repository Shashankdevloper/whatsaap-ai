function doPost(e) {
  try {
    // 1. Apna active Excel sheet open karein jisme data jayega
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    
    // 2. Jo webhook json aayega use parse karein
    var data = JSON.parse(e.postData.contents);

    // 3. Aaj ki date aur time (India standard timestamp nikalne ke liye)
    var timestamp = new Date();
    
    // 4. Row mein details push (columns format: Timestamp, Name, Phone, Event, Guests, Date, Budget, VisitTime, Notes)
    sheet.appendRow([
      timestamp, 
      data.name || "N/A", 
      data.phone || "N/A", 
      data.event || "N/A", 
      data.guests || "N/A", 
      data.date || "N/A", 
      data.budget || "N/A", 
      data.visitTime || "N/A", 
      data.notes || "N/A"
    ]);

    // 5. Success reply de do wapas server ko
    return ContentService.createTextOutput(JSON.stringify({"status": "success", "message": "Row added successfully!"}))
                         .setMimeType(ContentService.MimeType.JSON);
    
  } catch (error) {
    // Retry error case handling
    return ContentService.createTextOutput(JSON.stringify({"status": "error", "message": error.toString()}))
                         .setMimeType(ContentService.MimeType.JSON);
  }
}
