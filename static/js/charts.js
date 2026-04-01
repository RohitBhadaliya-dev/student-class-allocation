document.addEventListener("DOMContentLoaded", function(){
  var ctx1 = document.getElementById('studentStaffChart');
  if (ctx1) new Chart(ctx1,{type:'pie',data:{labels:['Students','Faculty'],datasets:[{data:[120,17],backgroundColor:['#198754','#dc3545']}]}});

  var ctx2 = document.getElementById('courseSubjectsChart');
  if (ctx2) new Chart(ctx2,{type:'doughnut',data:{labels:['B.Tech','M.Tech','BCA','Diploma'],datasets:[{data:[10,5,7,12],backgroundColor:['#0d6efd','#ffc107','#17a2b8','#6f42c1']}]}});

});
